-- ============================================================================
-- SCRIPT 05: PERFORMANCE INDEXES
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

-- Helper procedure to safely create indexes without throwing duplicate index errors
DELIMITER $$
DROP PROCEDURE IF EXISTS `sp_create_index_if_not_exists`$$
CREATE PROCEDURE `sp_create_index_if_not_exists`(
    IN target_table VARCHAR(64),
    IN index_name VARCHAR(64),
    IN index_definition VARCHAR(255)
)
BEGIN
    DECLARE index_count INT DEFAULT 0;
    SELECT COUNT(1) INTO index_count
    FROM information_schema.statistics
    WHERE table_schema = DATABASE()
      AND table_name = target_table
      AND index_name = index_name;

    IF index_count = 0 THEN
        SET @sql = CONCAT('CREATE INDEX `', index_name, '` ON `', target_table, '` ', index_definition);
        PREPARE stmt FROM @sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END IF;
END$$
DELIMITER ;

-- 1. Index for timetable departure lookups by route
CALL sp_create_index_if_not_exists('Schedule', 'idx_schedule_route_dep', '(route_id, departure_time)');

-- 2. Index for vehicle and crew scheduling conflicts
CALL sp_create_index_if_not_exists('Schedule', 'idx_schedule_bus_driver', '(bus_id, driver_id)');

-- 3. Index for operational trip date and status filtering
CALL sp_create_index_if_not_exists('Trip', 'idx_trip_date_status', '(service_date, status)');

-- 4. Composite index for ticket queries checking status and passenger loads per trip
CALL sp_create_index_if_not_exists('Ticket', 'idx_ticket_trip_status', '(trip_id, travel_status)');

-- 5. Index for passenger ticket history retrieval
CALL sp_create_index_if_not_exists('Ticket', 'idx_ticket_passenger', '(passenger_id)');

-- 6. Index for temporal revenue and hourly demand analytics
CALL sp_create_index_if_not_exists('Ticket', 'idx_ticket_booking_time', '(booking_time)');

-- 7. Index for trip delay retrieval
CALL sp_create_index_if_not_exists('Delay', 'idx_delay_trip', '(trip_id)');

-- 8. Index for stop delay hotspot analytics
CALL sp_create_index_if_not_exists('Delay', 'idx_delay_stop', '(stop_id)');

-- 9. Composite index for fleet maintenance audit and cost aggregation
CALL sp_create_index_if_not_exists('Maintenance', 'idx_maint_bus_date', '(bus_id, service_date)');

-- 10. Index for active bus depot dispatch availability
CALL sp_create_index_if_not_exists('Bus', 'idx_bus_status_depot', '(status, depot_id)');

-- 11. Index for driver license expiry alerts
CALL sp_create_index_if_not_exists('Driver', 'idx_driver_status_expiry', '(employment_status, license_expiry)');

-- Clean up helper procedure
DROP PROCEDURE IF EXISTS `sp_create_index_if_not_exists`;

SELECT 'Successfully created all recommended performance indexes.' AS status_message;
