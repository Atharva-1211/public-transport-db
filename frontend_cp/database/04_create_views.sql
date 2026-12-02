-- ============================================================================
-- SCRIPT 04: DATABASE VIEWS
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- ============================================================================

USE `public_transport_db`;

-- Drop existing views if already created
DROP VIEW IF EXISTS `vw_driver_workload`;
DROP VIEW IF EXISTS `vw_route_revenue`;
DROP VIEW IF EXISTS `vw_trip_performance`;
DROP VIEW IF EXISTS `vw_bus_availability`;
DROP VIEW IF EXISTS `vw_route_schedule_details`;
DROP VIEW IF EXISTS `vw_route_stop_details`;

-- ----------------------------------------------------------------------------
-- VIEW 1: vw_route_stop_details
-- Purpose: Complete sequential itinerary for all routes with stop details,
-- distance from origin, estimated travel minutes, and accessibility flags.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_route_stop_details` AS
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    r.source,
    r.destination,
    r.distance_km AS total_route_km,
    r.base_fare,
    r.status AS route_status,
    rs.stop_sequence,
    s.stop_id,
    s.stop_code,
    s.stop_name,
    s.locality,
    s.latitude,
    s.longitude,
    s.accessibility_available,
    rs.distance_from_start_km,
    rs.estimated_minutes_from_start
FROM `Route` r
INNER JOIN `RouteStop` rs ON r.route_id = rs.route_id
INNER JOIN `Stop` s ON rs.stop_id = s.stop_id
ORDER BY r.route_id, rs.stop_sequence;

-- ----------------------------------------------------------------------------
-- VIEW 2: vw_route_schedule_details
-- Purpose: Master operational timetable combining Route, assigned Bus,
-- Driver, Depot, and planned departure/arrival time windows.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_route_schedule_details` AS
SELECT 
    sc.schedule_id,
    sc.route_id,
    r.route_code,
    r.route_name,
    r.source,
    r.destination,
    sc.bus_id,
    b.registration_no AS bus_registration_no,
    b.bus_model,
    b.capacity AS bus_capacity,
    b.status AS bus_status,
    dp.depot_name,
    sc.driver_id,
    dr.employee_code AS driver_code,
    dr.driver_name,
    dr.phone AS driver_phone,
    dr.license_expiry,
    sc.departure_time,
    sc.arrival_time,
    TIMEDIFF(sc.arrival_time, sc.departure_time) AS scheduled_duration,
    sc.operating_days,
    sc.effective_from,
    sc.effective_to,
    sc.status AS schedule_status
FROM `Schedule` sc
INNER JOIN `Route` r ON sc.route_id = r.route_id
INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
INNER JOIN `Depot` dp ON b.depot_id = dp.depot_id
INNER JOIN `Driver` dr ON sc.driver_id = dr.driver_id;

-- ----------------------------------------------------------------------------
-- VIEW 3: vw_bus_availability
-- Purpose: Real-time fleet readiness tracker detailing bus condition,
-- active maintenance blockers, depot allocation, and dispatch eligibility.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_bus_availability` AS
SELECT 
    b.bus_id,
    b.registration_no,
    b.bus_model,
    b.capacity,
    b.status AS current_bus_status,
    dp.depot_id,
    dp.depot_name,
    dp.location AS depot_location,
    COUNT(CASE WHEN m.status IN ('SCHEDULED', 'IN_PROGRESS') THEN 1 END) AS active_maintenance_count,
    CASE 
        WHEN b.status = 'AVAILABLE' 
             AND COUNT(CASE WHEN m.status IN ('SCHEDULED', 'IN_PROGRESS') THEN 1 END) = 0 
        THEN 1 
        ELSE 0 
    END AS is_eligible_for_dispatch
FROM `Bus` b
INNER JOIN `Depot` dp ON b.depot_id = dp.depot_id
LEFT JOIN `Maintenance` m ON b.bus_id = m.bus_id
GROUP BY b.bus_id, b.registration_no, b.bus_model, b.capacity, b.status, dp.depot_id, dp.depot_name, dp.location;

-- ----------------------------------------------------------------------------
-- VIEW 4: vw_trip_performance
-- Purpose: Service punctuality, actual vs scheduled variance, passenger
-- loading, and recorded operational delays across individual trips.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_trip_performance` AS
SELECT 
    t.trip_id,
    t.service_date,
    t.status AS trip_status,
    t.remarks,
    r.route_id,
    r.route_code,
    r.route_name,
    b.registration_no AS bus_registration_no,
    b.capacity AS bus_capacity,
    dr.driver_name,
    sc.departure_time AS scheduled_departure,
    sc.arrival_time AS scheduled_arrival,
    t.actual_start,
    t.actual_end,
    -- Delay calculation in minutes (positive means late arrival)
    CASE 
        WHEN t.actual_end IS NOT NULL 
        THEN TIMESTAMPDIFF(MINUTE, 
             TIMESTAMP(t.service_date, sc.arrival_time), 
             t.actual_end)
        ELSE 0 
    END AS arrival_delay_minutes,
    COALESCE(SUM(d.delay_minutes), 0) AS total_logged_delay_minutes,
    COUNT(DISTINCT tk.ticket_id) AS total_tickets_issued,
    COUNT(DISTINCT CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.ticket_id END) AS valid_passengers_onboard
FROM `Trip` t
INNER JOIN `Schedule` sc ON t.schedule_id = sc.schedule_id
INNER JOIN `Route` r ON sc.route_id = r.route_id
INNER JOIN `Bus` b ON sc.bus_id = b.bus_id
INNER JOIN `Driver` dr ON sc.driver_id = dr.driver_id
LEFT JOIN `Delay` d ON t.trip_id = d.trip_id
LEFT JOIN `Ticket` tk ON t.trip_id = tk.trip_id
GROUP BY 
    t.trip_id, t.service_date, t.status, t.remarks, r.route_id, r.route_code, 
    r.route_name, b.registration_no, b.capacity, dr.driver_name, 
    sc.departure_time, sc.arrival_time, t.actual_start, t.actual_end;

-- ----------------------------------------------------------------------------
-- VIEW 5: vw_route_revenue
-- Purpose: Commercial performance per route, distinguishing between
-- earned revenue (USED/BOOKED) and refunded/cancelled fare amounts.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_route_revenue` AS
SELECT 
    r.route_id,
    r.route_code,
    r.route_name,
    r.base_fare,
    COUNT(DISTINCT t.trip_id) AS total_trips_run,
    COUNT(DISTINCT CASE WHEN t.status = 'COMPLETED' THEN t.trip_id END) AS completed_trips,
    COUNT(DISTINCT CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.ticket_id END) AS qualifying_tickets_sold,
    COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0.00 END), 0.00) AS total_earned_revenue,
    COUNT(DISTINCT CASE WHEN tk.travel_status IN ('CANCELLED', 'REFUNDED') THEN tk.ticket_id END) AS refunded_cancelled_tickets,
    COALESCE(SUM(CASE WHEN tk.travel_status IN ('CANCELLED', 'REFUNDED') THEN tk.fare ELSE 0.00 END), 0.00) AS total_refunded_fare
FROM `Route` r
LEFT JOIN `Schedule` sc ON r.route_id = sc.route_id
LEFT JOIN `Trip` t ON sc.schedule_id = t.schedule_id
LEFT JOIN `Ticket` tk ON t.trip_id = tk.trip_id
GROUP BY r.route_id, r.route_code, r.route_name, r.base_fare;

-- ----------------------------------------------------------------------------
-- VIEW 6: vw_driver_workload
-- Purpose: Crew roster management, total assignments, punctuality record,
-- and license validity countdown.
-- ----------------------------------------------------------------------------
CREATE VIEW `vw_driver_workload` AS
SELECT 
    dr.driver_id,
    dr.employee_code,
    dr.driver_name,
    dr.phone,
    dr.employment_status,
    dr.license_expiry,
    DATEDIFF(dr.license_expiry, CURDATE()) AS days_until_license_expiry,
    COUNT(DISTINCT sc.schedule_id) AS assigned_schedules_count,
    COUNT(DISTINCT t.trip_id) AS total_trips_assigned,
    COUNT(DISTINCT CASE WHEN t.status = 'COMPLETED' THEN t.trip_id END) AS completed_trips_count,
    COUNT(DISTINCT CASE WHEN t.status = 'DELAYED' THEN t.trip_id END) AS delayed_trips_count,
    COUNT(DISTINCT CASE WHEN t.status = 'CANCELLED' THEN t.trip_id END) AS cancelled_trips_count
FROM `Driver` dr
LEFT JOIN `Schedule` sc ON dr.driver_id = sc.driver_id
LEFT JOIN `Trip` t ON sc.schedule_id = t.schedule_id
GROUP BY 
    dr.driver_id, dr.employee_code, dr.driver_name, dr.phone, 
    dr.employment_status, dr.license_expiry;

SELECT 'Successfully created 6 database views for analytics and reporting.' AS status_message;
