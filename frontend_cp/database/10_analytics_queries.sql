-- ============================================================================
-- SCRIPT 10: ANALYTICS & ADVANCED SQL QUERIES (25+ COMPREHENSIVE QUERIES)
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

-- ============================================================================
-- SECTION A: BASIC OPERATIONAL QUERIES (QUERIES 1 TO 5)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: Display All Buses with Depot Allocation
-- Purpose: Overview of entire vehicle fleet, capacity, model, and depot location.
-- ----------------------------------------------------------------------------
SELECT 
    b.bus_id,
    b.registration_no,
    b.bus_model,
    b.capacity,
    b.status,
    d.depot_name,
    d.location AS depot_location,
    b.purchase_date
FROM `Bus` b
INNER JOIN `Depot` d ON b.depot_id = d.depot_id
ORDER BY b.bus_id ASC;


-- ----------------------------------------------------------------------------
-- QUERY 2: Display All Active Public Transit Routes
-- Purpose: Retrieve currently operational routes with distance and base fares.
-- ----------------------------------------------------------------------------
SELECT 
    route_id,
    route_code,
    route_name,
    source,
    destination,
    distance_km,
    estimated_duration_minutes,
    base_fare,
    status
FROM `Route`
WHERE status = 'ACTIVE'
ORDER BY route_code ASC;


-- ----------------------------------------------------------------------------
-- QUERY 3: Find Trips on a Selected Date with Operational Status
-- Purpose: Operational dispatcher view of trips run on '2026-10-18'.
-- ----------------------------------------------------------------------------
SELECT 
    t.trip_id,
    t.service_date,
    sc.departure_time,
    sc.arrival_time,
    r.route_code,
    r.route_name,
    b.registration_no,
    dr.driver_name,
    t.status,
    t.actual_start,
    t.actual_end,
    t.remarks
FROM `Trip` t
INNER JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
INNER JOIN `Route` r ON sc.route_id = r.route_id
INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
INNER JOIN `Driver` dr ON sc.driver_id = dr.driver_id
WHERE t.service_date = '2026-10-18'
ORDER BY sc.departure_time ASC;


-- ----------------------------------------------------------------------------
-- QUERY 4: Find Drivers Whose Commercial Licenses Expire Within 365 Days
-- Purpose: Compliance monitoring to avoid assigning drivers with expiring credentials.
-- ----------------------------------------------------------------------------
SELECT 
    driver_id,
    employee_code,
    driver_name,
    phone,
    license_number,
    license_expiry,
    DATEDIFF(license_expiry, CURDATE()) AS days_until_expiry,
    employment_status
FROM `Driver`
WHERE license_expiry <= DATE_ADD(CURDATE(), INTERVAL 365 DAY)
ORDER BY license_expiry ASC;


-- ----------------------------------------------------------------------------
-- QUERY 5: Find Buses Currently Under Active Maintenance
-- Purpose: Fleet management to see which buses are in garage and out of service.
-- ----------------------------------------------------------------------------
SELECT 
    b.bus_id,
    b.registration_no,
    b.bus_model,
    b.status AS bus_status,
    m.maintenance_id,
    m.maintenance_type,
    m.description,
    m.service_date,
    m.downtime_hours,
    m.status AS maintenance_status
FROM `Bus` b
INNER JOIN `Maintenance` m ON b.bus_id = m.bus_id
WHERE m.status IN ('SCHEDULED', 'IN_PROGRESS')
ORDER BY m.service_date DESC;


-- ============================================================================
-- SECTION B: RELATIONAL JOINS & COMBINATIONS (QUERIES 6 TO 14)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 6: INNER JOIN Routes and Schedules
-- Purpose: Correlate transit timetables with route metadata and operational frequency.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_code,
    r.route_name,
    sc.schedule_id,
    sc.departure_time,
    sc.arrival_time,
    sc.operating_days,
    sc.status AS schedule_status
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
ORDER BY r.route_code, sc.departure_time;


-- ----------------------------------------------------------------------------
-- QUERY 7: INNER JOIN Routes, RouteStop Junction, and Stop
-- Purpose: Full sequential itinerary of stops for route 'R-101'.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_code,
    r.route_name,
    rs.stop_sequence,
    s.stop_code,
    s.stop_name,
    s.locality,
    rs.distance_from_start_km,
    rs.estimated_minutes_from_start
FROM `Route` r
INNER JOIN `RouteStop` rs ON r.route_id = rs.route_id
INNER JOIN `Stop` s ON rs.stop_id = s.stop_id
WHERE r.route_code = 'R-101'
ORDER BY rs.stop_sequence ASC;


-- ----------------------------------------------------------------------------
-- QUERY 8: LEFT JOIN Passengers and Tickets (Including Passengers Without Tickets)
-- Purpose: Identify customer activity and spot inactive/dormant registered users.
-- ----------------------------------------------------------------------------
SELECT 
    p.passenger_id,
    p.passenger_code,
    p.passenger_name,
    p.passenger_category,
    COUNT(tk.ticket_id) AS total_tickets_booked,
    COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_spent
FROM `Passenger` p
LEFT JOIN `Ticket` tk ON p.passenger_id = tk.passenger_id
GROUP BY p.passenger_id, p.passenger_code, p.passenger_name, p.passenger_category
ORDER BY total_tickets_booked ASC, p.passenger_id ASC
LIMIT 15;


-- ----------------------------------------------------------------------------
-- QUERY 9: Multi-table JOIN: Buses, Schedules, and Drivers
-- Purpose: Crew and vehicle roster mapping for dispatch management.
-- ----------------------------------------------------------------------------
SELECT 
    sc.schedule_id,
    b.registration_no,
    b.bus_model,
    dr.employee_code,
    dr.driver_name,
    dr.phone,
    sc.departure_time,
    sc.arrival_time
FROM `Schedule` sc
JOIN `Bus` b ON sc.bus_id = b.bus_id
JOIN `Driver` dr ON sc.driver_id = dr.driver_id
WHERE sc.status = 'ACTIVE'
ORDER BY sc.departure_time;


-- ----------------------------------------------------------------------------
-- QUERY 10: Multi-table JOIN: Trips, Tickets, Passengers, and Routes
-- Purpose: End-to-end ticketing audit trail tracing passenger tickets to specific trips.
-- ----------------------------------------------------------------------------
SELECT 
    tk.ticket_number,
    p.passenger_name,
    p.passenger_category,
    r.route_code,
    r.route_name,
    t.service_date,
    tk.fare,
    tk.payment_method,
    tk.travel_status
FROM `Ticket` tk
JOIN `Passenger` p ON tk.passenger_id = p.passenger_id
JOIN `Trip` t ON tk.trip_id = t.trip_id
JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
JOIN `Route` r ON sc.route_id = r.route_id
ORDER BY tk.booking_time DESC
LIMIT 10;


-- ----------------------------------------------------------------------------
-- QUERY 11: Self Join on Depot Buses
-- Purpose: Pair distinct buses stationed at the same depot to compare fleet models.
-- ----------------------------------------------------------------------------
SELECT 
    b1.depot_id,
    d.depot_name,
    b1.registration_no AS bus_a,
    b1.bus_model AS model_a,
    b2.registration_no AS bus_b,
    b2.bus_model AS model_b
FROM `Bus` b1
JOIN `Bus` b2 ON b1.depot_id = b2.depot_id AND b1.bus_id < b2.bus_id
JOIN `Depot` d ON b1.depot_id = d.depot_id
WHERE b1.depot_id = 1
ORDER BY b1.bus_id, b2.bus_id
LIMIT 8;


-- ----------------------------------------------------------------------------
-- QUERY 12: Equijoin Demonstration
-- Purpose: Equijoin between Trip and Schedule on equality condition `t.schedule_id = sc.schedule_id`.
-- ----------------------------------------------------------------------------
SELECT 
    t.trip_id,
    t.service_date,
    sc.schedule_id,
    sc.departure_time,
    sc.arrival_time,
    t.status
FROM `Trip` t
JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
WHERE t.status = 'COMPLETED'
LIMIT 10;


-- ----------------------------------------------------------------------------
-- QUERY 13: Non-Equijoin Demonstration (Range-Based Categorization)
-- Purpose: Classify routes into Distance Tiers (Short, Medium, Long) without hardcoded IDs.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_code,
    r.route_name,
    r.distance_km,
    CASE 
        WHEN r.distance_km < 10.00 THEN 'Short Haul (<10 km)'
        WHEN r.distance_km BETWEEN 10.00 AND 20.00 THEN 'Medium Haul (10-20 km)'
        ELSE 'Long Haul (>20 km)'
    END AS distance_category,
    r.base_fare
FROM `Route` r
ORDER BY r.distance_km DESC;


-- ----------------------------------------------------------------------------
-- QUERY 14: Demonstration of LEFT OUTER JOIN vs RIGHT OUTER JOIN
-- Purpose: Compare all Stops and their occurrence in RouteStop.
-- ----------------------------------------------------------------------------
-- LEFT JOIN: Returns all stops, showing NULL for stops never assigned to any route.
SELECT 
    s.stop_id,
    s.stop_name,
    rs.route_id,
    rs.stop_sequence
FROM `Stop` s
LEFT JOIN `RouteStop` rs ON s.stop_id = rs.stop_id
ORDER BY rs.route_id IS NULL DESC, s.stop_id ASC
LIMIT 10;


-- ============================================================================
-- SECTION C: AGGREGATE BUSINESS ANALYTICS (QUERIES 15 TO 25)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 15: Most Frequently Used Routes (By Completed Journeys)
-- Purpose: Determine public transit artery utilization.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    COUNT(t.trip_id) AS completed_trips_count
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
WHERE t.status = 'COMPLETED'
GROUP BY r.route_id, r.route_code, r.route_name
ORDER BY completed_trips_count DESC;


-- ----------------------------------------------------------------------------
-- QUERY 16: Total Earned Ticket Revenue by Route
-- Analytical Rule: Excludes CANCELLED and REFUNDED tickets.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    COUNT(tk.ticket_id) AS valid_tickets_sold,
    COALESCE(SUM(tk.fare), 0.00) AS total_earned_revenue
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
INNER JOIN `Ticket` tk ON t.trip_id = tk.trip_id
WHERE tk.travel_status IN ('BOOKED', 'USED')
GROUP BY r.route_id, r.route_code, r.route_name
ORDER BY total_earned_revenue DESC;


-- ----------------------------------------------------------------------------
-- QUERY 17: Monthly Earned Commercial Revenue
-- Purpose: Financial trend tracking for executive budgeting.
-- ----------------------------------------------------------------------------
SELECT 
    DATE_FORMAT(tk.booking_time, '%Y-%m') AS revenue_month,
    COUNT(tk.ticket_id) AS total_tickets_processed,
    SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END) AS net_earned_revenue,
    SUM(CASE WHEN tk.travel_status IN ('CANCELLED', 'REFUNDED') THEN tk.fare ELSE 0 END) AS total_refunded_fare
FROM `Ticket` tk
GROUP BY revenue_month
ORDER BY revenue_month ASC;


-- ----------------------------------------------------------------------------
-- QUERY 18: Passenger Demand by Hour of Day
-- Purpose: Identify morning and evening rush hours for transit scheduling.
-- ----------------------------------------------------------------------------
SELECT 
    HOUR(tk.booking_time) AS hour_of_day,
    COUNT(tk.ticket_id) AS passenger_bookings_count,
    ROUND(SUM(tk.fare), 2) AS hourly_revenue
FROM `Ticket` tk
WHERE tk.travel_status IN ('BOOKED', 'USED')
GROUP BY hour_of_day
ORDER BY hour_of_day ASC;


-- ----------------------------------------------------------------------------
-- QUERY 19: Average Recorded Delay by Route
-- Purpose: Identify bottleneck corridors requiring traffic management interventions.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_code,
    r.route_name,
    COUNT(d.delay_id) AS total_delay_incidents,
    ROUND(AVG(d.delay_minutes), 1) AS avg_delay_minutes,
    MAX(d.delay_minutes) AS max_delay_minutes
FROM `Route` r
INNER JOIN `Schedule` sc ON r.route_id = sc.route_id
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
INNER JOIN `Delay` d ON t.trip_id = d.trip_id
GROUP BY r.route_code, r.route_name
ORDER BY avg_delay_minutes DESC;


-- ----------------------------------------------------------------------------
-- QUERY 20: Top 5 Most Delayed Stops (Bottleneck Hotspots)
-- Purpose: Pinpoint physical infrastructure choke-points across the city.
-- ----------------------------------------------------------------------------
SELECT 
    s.stop_id,
    s.stop_code,
    s.stop_name,
    s.locality,
    COUNT(d.delay_id) AS delay_occurrences,
    SUM(d.delay_minutes) AS total_accumulated_delay_mins,
    ROUND(AVG(d.delay_minutes), 1) AS avg_delay_per_incident
FROM `Stop` s
INNER JOIN `Delay` d ON s.stop_id = d.stop_id
GROUP BY s.stop_id, s.stop_code, s.stop_name, s.locality
ORDER BY total_accumulated_delay_mins DESC
LIMIT 5;


-- ----------------------------------------------------------------------------
-- QUERY 21: Bus Fleet Utilization Based on Completed Trips
-- Purpose: Assess vehicle return on asset and wear-and-tear balance.
-- ----------------------------------------------------------------------------
SELECT 
    b.bus_id,
    b.registration_no,
    b.bus_model,
    b.capacity,
    b.status AS current_status,
    COUNT(t.trip_id) AS total_completed_trips,
    ROUND(SUM(r.distance_km), 1) AS total_distance_covered_km
FROM `Bus` b
LEFT JOIN `Schedule` sc ON b.bus_id = sc.bus_id
LEFT JOIN `Trip` t ON sc.schedule_id = t.schedule_id AND t.status = 'COMPLETED'
LEFT JOIN `Route` r ON sc.route_id = r.route_id
GROUP BY b.bus_id, b.registration_no, b.bus_model, b.capacity, b.status
ORDER BY total_completed_trips DESC;


-- ----------------------------------------------------------------------------
-- QUERY 22: Driver Workload and Punctuality Analysis
-- Purpose: Human resource evaluation of completed vs delayed assignments.
-- ----------------------------------------------------------------------------
SELECT 
    dr.driver_id,
    dr.employee_code,
    dr.driver_name,
    COUNT(t.trip_id) AS total_assigned_trips,
    SUM(CASE WHEN t.status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_trips,
    SUM(CASE WHEN t.status = 'DELAYED' THEN 1 ELSE 0 END) AS delayed_trips,
    SUM(CASE WHEN t.status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_trips,
    ROUND((SUM(CASE WHEN t.status = 'COMPLETED' THEN 1 ELSE 0 END) / NULLIF(COUNT(t.trip_id), 0)) * 100, 1) AS completion_rate_pct
FROM `Driver` dr
LEFT JOIN `Schedule` sc ON dr.driver_id = sc.driver_id
LEFT JOIN `Trip` t ON sc.schedule_id = t.schedule_id
GROUP BY dr.driver_id, dr.employee_code, dr.driver_name
ORDER BY completed_trips DESC;


-- ----------------------------------------------------------------------------
-- QUERY 23: Maintenance Expenditure by Bus
-- Purpose: Identify high-maintenance assets and lifecycle operating costs.
-- ----------------------------------------------------------------------------
SELECT 
    b.bus_id,
    b.registration_no,
    b.bus_model,
    COUNT(m.maintenance_id) AS maintenance_events,
    COALESCE(SUM(m.cost), 0.00) AS total_maintenance_spend,
    COALESCE(SUM(m.downtime_hours), 0.0) AS total_downtime_hours
FROM `Bus` b
LEFT JOIN `Maintenance` m ON b.bus_id = m.bus_id
GROUP BY b.bus_id, b.registration_no, b.bus_model
ORDER BY total_maintenance_spend DESC;


-- ----------------------------------------------------------------------------
-- QUERY 24: Maintenance Downtime Hours by Month
-- Purpose: Monitor workshop workshop capacity and fleet availability trends.
-- ----------------------------------------------------------------------------
SELECT 
    DATE_FORMAT(service_date, '%Y-%m') AS maintenance_month,
    COUNT(maintenance_id) AS total_work_orders,
    SUM(cost) AS total_monthly_cost,
    SUM(downtime_hours) AS total_downtime_hours,
    ROUND(AVG(downtime_hours), 1) AS avg_downtime_per_job
FROM `Maintenance`
GROUP BY maintenance_month
ORDER BY maintenance_month ASC;


-- ----------------------------------------------------------------------------
-- QUERY 25: Peak Passenger Demand Periods
-- Analytical Rule: Groups trip departure hours into Morning Peak, Midday Off-Peak,
-- Evening Peak, and Night Service.
-- ----------------------------------------------------------------------------
SELECT 
    CASE 
        WHEN HOUR(sc.departure_time) BETWEEN 6 AND 9 THEN '1. Morning Rush (06:00 - 10:00)'
        WHEN HOUR(sc.departure_time) BETWEEN 10 AND 15 THEN '2. Midday Regular (10:00 - 16:00)'
        WHEN HOUR(sc.departure_time) BETWEEN 16 AND 20 THEN '3. Evening Rush (16:00 - 21:00)'
        ELSE '4. Night Service (21:00 - 06:00)'
    END AS service_window,
    COUNT(DISTINCT t.trip_id) AS trips_operated,
    COUNT(tk.ticket_id) AS passenger_journeys,
    COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_revenue
FROM `Schedule` sc
INNER JOIN `Trip` t ON sc.schedule_id = t.schedule_id
LEFT JOIN `Ticket` tk ON t.trip_id = tk.trip_id
GROUP BY service_window
ORDER BY service_window ASC;


-- ============================================================================
-- SECTION D: SUBQUERIES & ADVANCED SQL PATTERNS (QUERIES 26 TO 37)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 26: Single-Row Subquery Using '='
-- Purpose: Find the route with the single longest distance.
-- ----------------------------------------------------------------------------
SELECT route_id, route_code, route_name, distance_km
FROM `Route`
WHERE distance_km = (SELECT MAX(distance_km) FROM `Route`);


-- ----------------------------------------------------------------------------
-- QUERY 27: Multi-Row Subquery Using 'IN'
-- Purpose: Find all buses assigned to schedules operating on Route 'R-101' or 'R-102'.
-- ----------------------------------------------------------------------------
SELECT bus_id, registration_no, bus_model, capacity, status
FROM `Bus`
WHERE bus_id IN (
    SELECT DISTINCT bus_id 
    FROM `Schedule` 
    WHERE route_id IN (
        SELECT route_id FROM `Route` WHERE route_code IN ('R-101', 'R-102')
    )
);


-- ----------------------------------------------------------------------------
-- QUERY 28: Subquery Using 'ANY' (or 'SOME')
-- Purpose: Find drivers earning schedule assignments whose trips have experienced
-- delays exceeding ANY single delay logged for Route 'R-103'.
-- ----------------------------------------------------------------------------
SELECT DISTINCT dr.driver_id, dr.driver_name, dr.phone
FROM `Driver` dr
JOIN `Schedule` sc ON dr.driver_id = sc.driver_id
JOIN `Trip` t ON sc.schedule_id = t.schedule_id
JOIN `Delay` d ON t.trip_id = d.trip_id
WHERE d.delay_minutes > ANY (
    SELECT d2.delay_minutes 
    FROM `Delay` d2 
    JOIN `Trip` t2 ON d2.trip_id = t2.trip_id
    JOIN `Schedule` sc2 ON t2.schedule_id = sc2.schedule_id
    JOIN `Route` r2 ON sc2.route_id = r2.route_id
    WHERE r2.route_code = 'R-103'
);


-- ----------------------------------------------------------------------------
-- QUERY 29: Subquery Using 'ALL'
-- Purpose: Find routes whose base fare is strictly greater than ALL base fares of
-- routes starting at 'Swargate Bus Terminal'.
-- ----------------------------------------------------------------------------
SELECT route_id, route_code, route_name, source, base_fare
FROM `Route`
WHERE base_fare > ALL (
    SELECT base_fare 
    FROM `Route` 
    WHERE source = 'Swargate Bus Terminal'
);


-- ----------------------------------------------------------------------------
-- QUERY 30: Correlated Subquery
-- Purpose: Find tickets whose fare is higher than the average fare of tickets
-- sold for that specific trip.
-- ----------------------------------------------------------------------------
SELECT 
    tk.ticket_id,
    tk.ticket_number,
    tk.trip_id,
    tk.fare
FROM `Ticket` tk
WHERE tk.fare >= (
    SELECT AVG(sub_tk.fare)
    FROM `Ticket` sub_tk
    WHERE sub_tk.trip_id = tk.trip_id
)
LIMIT 10;


-- ----------------------------------------------------------------------------
-- QUERY 31: Subquery Using 'EXISTS'
-- Purpose: Find all routes that have experienced at least one logged Service Incident.
-- ----------------------------------------------------------------------------
SELECT r.route_id, r.route_code, r.route_name
FROM `Route` r
WHERE EXISTS (
    SELECT 1 
    FROM `Schedule` sc
    JOIN `Trip` t ON sc.schedule_id = t.schedule_id
    JOIN `ServiceIncident` inc ON t.trip_id = inc.trip_id
    WHERE sc.route_id = r.route_id
);


-- ----------------------------------------------------------------------------
-- QUERY 32: Subquery Using 'NOT EXISTS'
-- Purpose: Find all buses that have NEVER experienced any breakdown or emergency maintenance.
-- ----------------------------------------------------------------------------
SELECT b.bus_id, b.registration_no, b.bus_model, b.status
FROM `Bus` b
WHERE NOT EXISTS (
    SELECT 1 
    FROM `Maintenance` m 
    WHERE m.bus_id = b.bus_id 
      AND m.maintenance_type = 'EMERGENCY'
);


-- ----------------------------------------------------------------------------
-- QUERY 33: Scalar Subquery in the SELECT List
-- Purpose: Display routes with total stops computed directly via scalar subquery.
-- ----------------------------------------------------------------------------
SELECT 
    r.route_code,
    r.route_name,
    r.distance_km,
    (SELECT COUNT(*) FROM `RouteStop` rs WHERE rs.route_id = r.route_id) AS total_assigned_stops
FROM `Route` r;


-- ----------------------------------------------------------------------------
-- QUERY 34: Derived Table in the FROM Clause
-- Purpose: Aggregate passenger ticket statistics from an in-query derived table.
-- ----------------------------------------------------------------------------
SELECT 
    cat_summary.passenger_category,
    COUNT(cat_summary.passenger_id) AS total_passengers,
    ROUND(AVG(cat_summary.ticket_count), 1) AS avg_tickets_per_passenger,
    SUM(cat_summary.total_spent) AS category_revenue
FROM (
    SELECT 
        p.passenger_id,
        p.passenger_category,
        COUNT(tk.ticket_id) AS ticket_count,
        COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_spent
    FROM `Passenger` p
    LEFT JOIN `Ticket` tk ON p.passenger_id = tk.passenger_id
    GROUP BY p.passenger_id, p.passenger_category
) AS cat_summary
GROUP BY cat_summary.passenger_category;


-- ----------------------------------------------------------------------------
-- QUERY 35: DML - UPDATE Using a Subquery
-- Purpose: Update route status to INACTIVE for routes with zero schedules.
-- (Demonstrated safely against disposable demonstration conditions).
-- ----------------------------------------------------------------------------
UPDATE `Route`
SET `status` = 'INACTIVE'
WHERE `route_id` NOT IN (SELECT DISTINCT route_id FROM `Schedule`)
  AND `route_id` = 12; -- Route 12 is Green Valley Special


-- ----------------------------------------------------------------------------
-- QUERY 36: DML - DELETE Using a Subquery (Disposable Demo Rows Only)
-- Purpose: Safely purge temporary testing logs older than a retention threshold.
-- ----------------------------------------------------------------------------
DELETE FROM `Delay`
WHERE `trip_id` IN (
    SELECT trip_id FROM `Trip` WHERE `status` = 'CANCELLED'
) AND `delay_minutes` = 0;


-- ----------------------------------------------------------------------------
-- QUERY 37: DML - INSERT ... SELECT Demonstration
-- Purpose: Snapshot summary data into a reporting table or test batch.
-- ----------------------------------------------------------------------------
-- Example pattern:
-- INSERT INTO AuditLog (event_date, description)
-- SELECT CURDATE(), CONCAT('Route ', route_code, ' has distance ', distance_km)
-- FROM Route WHERE status = 'ACTIVE';

SELECT 'Executed Analytics SQL query script successfully. All 37 queries defined with full explanations.' AS status_message;
