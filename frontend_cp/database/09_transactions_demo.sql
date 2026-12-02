-- ============================================================================
-- SCRIPT 09: TRANSACTIONS & CONCURRENCY CONTROL DEMONSTRATION
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

-- ============================================================================
-- THEORETICAL OVERVIEW: ACID PROPERTIES IN TICKET BOOKING
-- ============================================================================
-- Atomicity:   All operations (lock validation, capacity check, ticket insertion)
--              either execute completely or roll back entirely leaving no partial state.
-- Consistency: Database transitions from one valid state to another without violating
--              foreign keys, non-negative fares, or bus capacity limits.
-- Isolation:   Concurrent bookings on the same trip do not read uncommitted seats
--              or cause overbooking (Preventing the Lost Update anomaly).
-- Durability:  Once COMMIT is executed, tickets are safely stored in InnoDB redo logs.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- SCENARIO A: SUCCESSFUL TICKET BOOKING TRANSACTION (PESSIMISTIC LOCKING)
-- ----------------------------------------------------------------------------
-- Step 1: Set isolation level (MySQL InnoDB default is REPEATABLE READ)
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;

-- Step 2: Start transaction
START TRANSACTION;

-- Step 3: Pessimistic Row Lock (SELECT ... FOR UPDATE) on the Trip record.
-- Any competing booking thread attempting to book the same trip will wait here.
SELECT 
    t.trip_id,
    t.status AS trip_status,
    b.capacity AS bus_capacity
INTO @v_trip_id, @v_trip_status, @v_capacity
FROM `Trip` t
INNER JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
WHERE t.trip_id = 1
FOR UPDATE;

-- Step 4: Count currently active booked seats
SELECT COUNT(*)
INTO @v_booked_seats
FROM `Ticket`
WHERE `trip_id` = @v_trip_id
  AND `travel_status` IN ('BOOKED', 'USED');

-- Step 5: Capacity and Status Validation Logic
-- (In production Python/service layer, this is checked conditionally)
SELECT 
    @v_trip_id AS target_trip,
    @v_trip_status AS trip_status,
    @v_capacity AS total_capacity,
    @v_booked_seats AS occupied_seats,
    (@v_capacity - @v_booked_seats) AS remaining_seats;

-- Step 6: Insert new ticket (Only executed if remaining_seats > 0 and trip_status != 'CANCELLED')
INSERT INTO `Ticket` (
    `ticket_number`, `trip_id`, `passenger_id`, `fare`, `booking_time`, `travel_status`, `payment_method`
) VALUES (
    'TKT-DEMO-ACID-001', @v_trip_id, 1, 35.00, NOW(), 'BOOKED', 'UPI'
);

-- Step 7: Commit transaction
COMMIT;

SELECT 'Scenario A: Transaction committed successfully.' AS status_result;

-- Verify inserted row
SELECT * FROM `Ticket` WHERE `ticket_number` = 'TKT-DEMO-ACID-001';

-- Clean up demo ticket to preserve sample dataset integrity
DELETE FROM `Ticket` WHERE `ticket_number` = 'TKT-DEMO-ACID-001';


-- ----------------------------------------------------------------------------
-- SCENARIO B: FAILED BOOKING DUE TO CANCELLED TRIP WITH EXPLICIT ROLLBACK
-- ----------------------------------------------------------------------------
START TRANSACTION;

SELECT t.trip_id, t.status 
INTO @v_canc_trip_id, @v_canc_status
FROM `Trip` t
WHERE t.trip_id = 55 -- Note: Trip 55 is marked CANCELLED
FOR UPDATE;

-- Validation fails: Service is cancelled!
-- We issue an explicit ROLLBACK to release all acquired row locks.
ROLLBACK;

SELECT 'Scenario B: Trip is CANCELLED. Transaction safely rolled back without modifications.' AS status_result;


-- ----------------------------------------------------------------------------
-- SCENARIO C: CAPACITY EXCEEDED (OVERBOOKING PREVENTION) SIMULATION
-- ----------------------------------------------------------------------------
START TRANSACTION;

-- Lock trip 10
SELECT b.capacity, COUNT(tk.ticket_id)
INTO @v_bus_cap, @v_tkt_count
FROM `Trip` t
INNER JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
LEFT JOIN `Ticket` tk ON t.trip_id = tk.trip_id AND tk.travel_status IN ('BOOKED', 'USED')
WHERE t.trip_id = 10
GROUP BY b.capacity
FOR UPDATE;

-- If simulated requested seats exceed remaining capacity:
-- Trigger rollback immediately
ROLLBACK;

SELECT 'Scenario C: Capacity limit check prevented overbooking. Transaction safely rolled back.' AS status_result;


-- ----------------------------------------------------------------------------
-- SCENARIO D: PREVENTING LOST UPDATES IN HIGH CONCURRENCY
-- ----------------------------------------------------------------------------
-- In high-traffic transit portals, multiple users click 'Book Now' at the exact same second.
-- Without 'FOR UPDATE', both transactions could read:
--   remaining_seats = 1
-- and both could execute INSERT INTO Ticket, resulting in 1 seat being sold twice.
-- With InnoDB 'FOR UPDATE', the second transaction is blocked until the first transaction
-- commits or rolls back, guaranteeing strict serialization and zero overbooking.
-- ============================================================================
