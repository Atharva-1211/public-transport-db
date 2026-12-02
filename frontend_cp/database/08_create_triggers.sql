-- ============================================================================
-- SCRIPT 08: BUSINESS RULE TRIGGERS
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

DROP TRIGGER IF EXISTS `trg_prevent_ticket_cancelled_trip`;
DROP TRIGGER IF EXISTS `trg_check_ticket_fare`;
DROP TRIGGER IF EXISTS `trg_bus_maintenance_start`;
DROP TRIGGER IF EXISTS `trg_bus_maintenance_status_update`;

DELIMITER $$

-- ----------------------------------------------------------------------------
-- TRIGGER 1: trg_prevent_ticket_cancelled_trip
-- Event: BEFORE INSERT ON Ticket
-- Business Rule: Reject any ticket booking attempt if the trip is CANCELLED.
-- ----------------------------------------------------------------------------
CREATE TRIGGER `trg_prevent_ticket_cancelled_trip`
BEFORE INSERT ON `Ticket`
FOR EACH ROW
BEGIN
    DECLARE v_trip_status VARCHAR(20);

    SELECT `status` INTO v_trip_status
    FROM `Trip`
    WHERE `trip_id` = NEW.trip_id;

    IF v_trip_status = 'CANCELLED' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Business Rule Violation: Cannot issue ticket for a CANCELLED service trip.';
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- TRIGGER 2: trg_check_ticket_fare
-- Event: BEFORE INSERT ON Ticket
-- Business Rule: Enforce non-negative fare values.
-- ----------------------------------------------------------------------------
CREATE TRIGGER `trg_check_ticket_fare`
BEFORE INSERT ON `Ticket`
FOR EACH ROW
BEGIN
    IF NEW.fare < 0.00 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Data Validation Violation: Ticket fare cannot be negative.';
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- TRIGGER 3: trg_bus_maintenance_start
-- Event: AFTER INSERT ON Maintenance
-- Business Rule: When active maintenance is recorded, transition Bus to MAINTENANCE.
-- ----------------------------------------------------------------------------
CREATE TRIGGER `trg_bus_maintenance_start`
AFTER INSERT ON `Maintenance`
FOR EACH ROW
BEGIN
    IF NEW.status IN ('SCHEDULED', 'IN_PROGRESS') THEN
        UPDATE `Bus`
        SET `status` = 'MAINTENANCE'
        WHERE `bus_id` = NEW.bus_id
          AND `status` != 'INACTIVE';
    END IF;
END$$

-- ----------------------------------------------------------------------------
-- TRIGGER 4: trg_bus_maintenance_status_update
-- Event: AFTER UPDATE ON Maintenance
-- Business Rule: When maintenance is updated, restore Bus to AVAILABLE only if
-- no other incomplete maintenance exists for this bus.
-- ----------------------------------------------------------------------------
CREATE TRIGGER `trg_bus_maintenance_status_update`
AFTER UPDATE ON `Maintenance`
FOR EACH ROW
BEGIN
    DECLARE v_remaining_active_jobs INT DEFAULT 0;

    -- If marked completed, check if bus is free of all other maintenance
    IF NEW.status = 'COMPLETED' AND OLD.status != 'COMPLETED' THEN
        SELECT COUNT(*)
        INTO v_remaining_active_jobs
        FROM `Maintenance`
        WHERE `bus_id` = NEW.bus_id
          AND `maintenance_id` != NEW.maintenance_id
          AND `status` IN ('SCHEDULED', 'IN_PROGRESS');

        IF v_remaining_active_jobs = 0 THEN
            UPDATE `Bus`
            SET `status` = 'AVAILABLE'
            WHERE `bus_id` = NEW.bus_id
              AND `status` = 'MAINTENANCE';
        END IF;
    ELSEIF NEW.status IN ('SCHEDULED', 'IN_PROGRESS') THEN
        UPDATE `Bus`
        SET `status` = 'MAINTENANCE'
        WHERE `bus_id` = NEW.bus_id
          AND `status` != 'INACTIVE';
    END IF;
END$$

DELIMITER ;

SELECT 'Successfully created all 4 business triggers.' AS status_message;

-- ============================================================================
-- TRIGGER TEST SUITE (Run manually in MySQL Workbench to verify behavior)
-- ============================================================================

-- TEST 1 (EXPECTED TO FAIL): Attempting to book a ticket for a cancelled trip
-- Expected Error: 'Business Rule Violation: Cannot issue ticket for a CANCELLED service trip.'
-- ----------------------------------------------------------------------------
-- INSERT INTO Ticket (ticket_number, trip_id, passenger_id, fare, travel_status, payment_method)
-- VALUES ('TEST-FAIL-001', 55, 1, 35.00, 'BOOKED', 'UPI'); -- Note: Trip 55 is CANCELLED

-- TEST 2 (EXPECTED TO FAIL): Attempting to insert a negative fare
-- Expected Error: 'Data Validation Violation: Ticket fare cannot be negative.'
-- ----------------------------------------------------------------------------
-- INSERT INTO Ticket (ticket_number, trip_id, passenger_id, fare, travel_status, payment_method)
-- VALUES ('TEST-FAIL-002', 1, 1, -25.00, 'BOOKED', 'UPI');

-- TEST 3 (EXPECTED TO PASS): Maintenance insert triggers bus status update
-- ----------------------------------------------------------------------------
-- INSERT INTO Maintenance (bus_id, service_date, maintenance_type, description, cost, downtime_hours, status)
-- VALUES (1, CURDATE(), 'INSPECTION', 'Test trigger inspection', 500.00, 1.0, 'IN_PROGRESS');
-- SELECT bus_id, registration_no, status FROM Bus WHERE bus_id = 1; -- Status should be 'MAINTENANCE'
