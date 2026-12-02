-- ============================================================================
-- SCRIPT 06: STORED PROCEDURES
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

DROP PROCEDURE IF EXISTS `sp_get_route_schedule`;
DROP PROCEDURE IF EXISTS `sp_get_revenue_summary`;
DROP PROCEDURE IF EXISTS `sp_get_trip_passenger_count`;
DROP PROCEDURE IF EXISTS `sp_complete_maintenance`;

DELIMITER $$

-- ----------------------------------------------------------------------------
-- PROCEDURE 1: sp_get_route_schedule
-- Returns all active timetables for a specific route with vehicle and crew details.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE `sp_get_route_schedule`(
    IN p_route_id INT
)
BEGIN
    SELECT 
        sc.schedule_id,
        r.route_id,
        r.route_code,
        r.route_name,
        r.source,
        r.destination,
        b.bus_id,
        b.registration_no,
        b.bus_model,
        b.capacity AS bus_capacity,
        dr.driver_id,
        dr.employee_code,
        dr.driver_name,
        dr.phone AS driver_phone,
        sc.departure_time,
        sc.arrival_time,
        sc.operating_days,
        sc.status AS schedule_status
    FROM `Schedule` sc
    INNER JOIN `Route` r ON sc.route_id = r.route_id
    INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
    INNER JOIN `Driver` dr ON sc.driver_id = dr.driver_id
    WHERE sc.route_id = p_route_id
      AND sc.status = 'ACTIVE'
    ORDER BY sc.departure_time ASC;
END$$

-- ----------------------------------------------------------------------------
-- PROCEDURE 2: sp_get_revenue_summary
-- Calculates revenue, ticket counts, and refunds between two service dates.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE `sp_get_revenue_summary`(
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    SELECT 
        COUNT(DISTINCT t.trip_id) AS total_trips_conducted,
        COUNT(DISTINCT tk.ticket_id) AS total_tickets_issued,
        COUNT(DISTINCT CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.ticket_id END) AS earned_tickets_count,
        COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0.00 END), 0.00) AS total_earned_revenue,
        COUNT(DISTINCT CASE WHEN tk.travel_status IN ('CANCELLED', 'REFUNDED') THEN tk.ticket_id END) AS cancelled_refunded_count,
        COALESCE(SUM(CASE WHEN tk.travel_status IN ('CANCELLED', 'REFUNDED') THEN tk.fare ELSE 0.00 END), 0.00) AS total_refunded_amount
    FROM `Trip` t
    INNER JOIN `Ticket` tk ON t.trip_id = tk.trip_id
    WHERE t.service_date BETWEEN p_start_date AND p_end_date;
END$$

-- ----------------------------------------------------------------------------
-- PROCEDURE 3: sp_get_trip_passenger_count
-- Evaluates trip loading, bus capacity, remaining available seats, and occupancy %.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE `sp_get_trip_passenger_count`(
    IN p_trip_id INT
)
BEGIN
    SELECT 
        t.trip_id,
        t.service_date,
        t.status AS trip_status,
        b.bus_id,
        b.registration_no,
        b.capacity AS total_capacity,
        COUNT(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN 1 END) AS booked_passenger_count,
        (b.capacity - COUNT(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN 1 END)) AS remaining_capacity,
        ROUND((COUNT(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN 1 END) / b.capacity) * 100.0, 2) AS occupancy_percentage
    FROM `Trip` t
    INNER JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
    INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
    LEFT JOIN `Ticket` tk ON t.trip_id = tk.trip_id
    WHERE t.trip_id = p_trip_id
    GROUP BY t.trip_id, t.service_date, t.status, b.bus_id, b.registration_no, b.capacity;
END$$

-- ----------------------------------------------------------------------------
-- PROCEDURE 4: sp_complete_maintenance
-- Completes maintenance safely and verifies no other active work exists
-- before restoring bus status to 'AVAILABLE'.
-- ----------------------------------------------------------------------------
CREATE PROCEDURE `sp_complete_maintenance`(
    IN p_maintenance_id INT,
    IN p_completion_date DATE,
    IN p_actual_cost DECIMAL(10,2),
    IN p_actual_downtime DECIMAL(6,2)
)
BEGIN
    DECLARE v_bus_id INT;
    DECLARE v_remaining_active_maintenance INT DEFAULT 0;
    DECLARE v_current_status VARCHAR(20);

    -- Find bus_id and current status
    SELECT m.bus_id, m.status 
    INTO v_bus_id, v_current_status
    FROM `Maintenance` m
    WHERE m.maintenance_id = p_maintenance_id;

    IF v_bus_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Maintenance record not found.';
    END IF;

    -- Update maintenance record
    UPDATE `Maintenance`
    SET 
        `status` = 'COMPLETED',
        `completion_date` = COALESCE(p_completion_date, CURDATE()),
        `cost` = COALESCE(p_actual_cost, `cost`),
        `downtime_hours` = COALESCE(p_actual_downtime, `downtime_hours`)
    WHERE `maintenance_id` = p_maintenance_id;

    -- Count if the bus has ANY other scheduled or in-progress maintenance records
    SELECT COUNT(*)
    INTO v_remaining_active_maintenance
    FROM `Maintenance`
    WHERE `bus_id` = v_bus_id
      AND `maintenance_id` != p_maintenance_id
      AND `status` IN ('SCHEDULED', 'IN_PROGRESS');

    -- Restore bus status to AVAILABLE ONLY IF no other active maintenance exists
    IF v_remaining_active_maintenance = 0 THEN
        UPDATE `Bus`
        SET `status` = 'AVAILABLE'
        WHERE `bus_id` = v_bus_id
          AND `status` = 'MAINTENANCE';
    END IF;

    SELECT 
        p_maintenance_id AS maintenance_id,
        v_bus_id AS bus_id,
        'COMPLETED' AS maintenance_status,
        v_remaining_active_maintenance AS remaining_active_maintenance_jobs,
        (SELECT status FROM Bus WHERE bus_id = v_bus_id) AS updated_bus_status,
        'Maintenance successfully recorded and bus state audited.' AS message;
END$$

DELIMITER ;

SELECT 'Successfully created 4 stored procedures.' AS status_message;
