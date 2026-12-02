-- ============================================================================
-- SCRIPT 11: QUERY OPTIMIZATION & EXECUTION PLAN ANALYSIS (EXPLAIN / EXPLAIN ANALYZE)
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

-- ============================================================================
-- 1. UNDERSTANDING THE EXPLAIN OUTPUT COLUMNS
-- ============================================================================
-- `id`: The sequential identifier for each SELECT query within a multi-table or nested statement.
-- `select_type`: Type of query (SIMPLE, PRIMARY, SUBQUERY, DERIVED).
-- `table`: Name of table referenced in that execution step.
-- `type`: JOIN access type. Best to worst: system -> const -> eq_ref -> ref -> range -> index -> ALL (Full Table Scan).
-- `possible_keys`: Indexes MySQL considered using to find rows.
-- `key`: The actual index MySQL selected. If NULL, MySQL performed a table scan.
-- `key_len`: Length of key used in bytes (smaller is generally faster, indicates composite prefix usage).
-- `ref`: Columns or constants compared to the index.
-- `rows`: Estimated number of rows MySQL must examine to execute the query.
-- `filtered`: Estimated percentage of rows filtered by table condition.
-- `Extra`: Critical execution details ('Using index' = Covering index; 'Using where' = Row filtering;
--          'Using temporary' = Temp table created; 'Using filesort' = Extra sorting pass needed).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- EXPERIMENT 1: ANALYZING TICKET REVENUE BY ROUTE
-- ----------------------------------------------------------------------------
-- Standard EXPLAIN plan:
EXPLAIN
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    COUNT(tk.ticket_id) AS valid_tickets,
    SUM(tk.fare) AS total_revenue
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
INNER JOIN `Ticket` tk ON t.trip_id = tk.trip_id
WHERE tk.travel_status IN ('BOOKED', 'USED')
GROUP BY r.route_id, r.route_code, r.route_name;

-- EXPLAIN ANALYZE (MySQL 8.0.18+ provides actual tree execution timing and cost):
EXPLAIN ANALYZE
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    COUNT(tk.ticket_id) AS valid_tickets,
    SUM(tk.fare) AS total_revenue
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
INNER JOIN `Ticket` tk ON t.trip_id = tk.trip_id
WHERE tk.travel_status IN ('BOOKED', 'USED')
GROUP BY r.route_id, r.route_code, r.route_name;


-- ----------------------------------------------------------------------------
-- EXPERIMENT 2: BEFORE VS AFTER INDEX COMPARISON
-- Query: Find all delays at a specific stop on a given service date
-- ----------------------------------------------------------------------------

-- Step A: Inspect query plan WITHOUT dedicated composite index on Delay(stop_id, recorded_at)
EXPLAIN
SELECT d.delay_id, d.delay_minutes, d.reason, d.recorded_at
FROM `Delay` d
WHERE d.stop_id = 4
  AND d.recorded_at >= '2026-10-18 00:00:00';

-- Step B: Create composite covering index to optimize the query
-- CREATE INDEX idx_delay_stop_time ON Delay(stop_id, recorded_at, delay_minutes);

-- Step C: Inspect query plan AFTER composite index:
-- Notice:
--   1. 'type' switches from 'ref' or 'ALL' to 'range' / 'ref' with Covering Index ('Using index').
--   2. 'rows' examined drops significantly.
--   3. No disk reads required if all queried attributes are contained directly in the B-Tree leaf pages.


-- ----------------------------------------------------------------------------
-- EXPERIMENT 3: AVOIDING INEFFICIENT SUBQUERIES USING INNER JOIN
-- ----------------------------------------------------------------------------
-- Unoptimized Correlated Subquery approach:
EXPLAIN
SELECT t.trip_id, t.service_date, t.status
FROM `Trip` t
WHERE t.trip_id IN (
    SELECT d.trip_id FROM `Delay` d WHERE d.delay_minutes > 15
);

-- Optimized INNER JOIN with DISTINCT or GROUP BY:
EXPLAIN
SELECT DISTINCT t.trip_id, t.service_date, t.status
FROM `Trip` t
INNER JOIN `Delay` d ON t.trip_id = d.trip_id
WHERE d.delay_minutes > 15;

-- Optimization Commentary:
-- The INNER JOIN pattern enables MySQL's query optimizer to select the driving table,
-- utilize foreign-key indexes efficiently, and eliminate redundant sub-select iterations.

-- Note on Hardware & Benchmarks:
-- Benchmark numbers and timing will vary based on CPU frequency, storage type (NVMe SSD vs HDD),
-- buffer pool sizing (innodb_buffer_pool_size), and operating system thread scheduling.
