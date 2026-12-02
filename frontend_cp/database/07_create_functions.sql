-- ============================================================================
-- SCRIPT 07: STORED FUNCTIONS
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

DROP FUNCTION IF EXISTS `fn_route_stop_count`;
DROP FUNCTION IF EXISTS `fn_trip_total_revenue`;

DELIMITER $$

-- ----------------------------------------------------------------------------
-- FUNCTION 1: fn_route_stop_count
-- Input: route_id (INT)
-- Output: Total number of assigned stops on the route
-- Workbench Example: SELECT fn_route_stop_count(1) AS total_stops;
-- ----------------------------------------------------------------------------
CREATE FUNCTION `fn_route_stop_count`(
    p_route_id INT
)
RETURNS INT
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE v_count INT DEFAULT 0;

    SELECT COUNT(*)
    INTO v_count
    FROM `RouteStop`
    WHERE `route_id` = p_route_id;

    RETURN v_count;
END$$

-- ----------------------------------------------------------------------------
-- FUNCTION 2: fn_trip_total_revenue
-- Input: trip_id (INT)
-- Output: Total earned commercial revenue for the trip (BOOKED / USED tickets only)
-- Workbench Example: SELECT fn_trip_total_revenue(1) AS trip_revenue;
-- ----------------------------------------------------------------------------
CREATE FUNCTION `fn_trip_total_revenue`(
    p_trip_id INT
)
RETURNS DECIMAL(10,2)
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE v_revenue DECIMAL(10,2) DEFAULT 0.00;

    SELECT COALESCE(SUM(fare), 0.00)
    INTO v_revenue
    FROM `Ticket`
    WHERE `trip_id` = p_trip_id
      AND `travel_status` IN ('BOOKED', 'USED');

    RETURN v_revenue;
END$$

DELIMITER ;

SELECT 'Successfully created 2 stored functions.' AS status_message;
