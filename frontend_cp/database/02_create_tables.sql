-- ============================================================================
-- SCRIPT 02: DDL - CREATE 13 CORE TABLES AND CONSTRAINTS
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- Storage Engine: InnoDB (Supports ACID Transactions, Foreign Keys, Row-Level Locking)
-- ============================================================================

USE `public_transport_db`;

-- Drop tables in reverse dependency order for clean re-execution if needed
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS `ServiceIncident`;
DROP TABLE IF EXISTS `Delay`;
DROP TABLE IF EXISTS `Ticket`;
DROP TABLE IF EXISTS `Passenger`;
DROP TABLE IF EXISTS `Maintenance`;
DROP TABLE IF EXISTS `Trip`;
DROP TABLE IF EXISTS `Schedule`;
DROP TABLE IF EXISTS `RouteStop`;
DROP TABLE IF EXISTS `Stop`;
DROP TABLE IF EXISTS `Route`;
DROP TABLE IF EXISTS `Driver`;
DROP TABLE IF EXISTS `Bus`;
DROP TABLE IF EXISTS `Depot`;
SET FOREIGN_KEY_CHECKS = 1;

-- ----------------------------------------------------------------------------
-- TABLE 1: Depot
-- Stores transport terminals/garages where buses are parked, fueled, and maintained.
-- ----------------------------------------------------------------------------
CREATE TABLE `Depot` (
    `depot_id` INT AUTO_INCREMENT PRIMARY KEY,
    `depot_name` VARCHAR(100) NOT NULL UNIQUE,
    `location` VARCHAR(255) NOT NULL,
    `contact_number` VARCHAR(20) NULL,
    `capacity` INT NOT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `chk_depot_capacity` CHECK (`capacity` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 2: Bus
-- Fleet vehicle inventory tracking registration, seating capacity, and status.
-- ----------------------------------------------------------------------------
CREATE TABLE `Bus` (
    `bus_id` INT AUTO_INCREMENT PRIMARY KEY,
    `registration_no` VARCHAR(20) NOT NULL UNIQUE,
    `bus_model` VARCHAR(100) NOT NULL,
    `capacity` INT NOT NULL,
    `status` ENUM('AVAILABLE', 'IN_SERVICE', 'MAINTENANCE', 'INACTIVE') NOT NULL DEFAULT 'AVAILABLE',
    `depot_id` INT NOT NULL,
    `purchase_date` DATE NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `chk_bus_capacity` CHECK (`capacity` > 0),
    CONSTRAINT `fk_bus_depot` FOREIGN KEY (`depot_id`)
        REFERENCES `Depot` (`depot_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 3: Driver
-- Professional drivers, employment details, and license validity tracking.
-- ----------------------------------------------------------------------------
CREATE TABLE `Driver` (
    `driver_id` INT AUTO_INCREMENT PRIMARY KEY,
    `employee_code` VARCHAR(20) NOT NULL UNIQUE,
    `driver_name` VARCHAR(100) NOT NULL,
    `phone` VARCHAR(20) UNIQUE NULL,
    `license_number` VARCHAR(50) NOT NULL UNIQUE,
    `license_category` VARCHAR(30) NOT NULL DEFAULT 'HEAVY_PASSENGER_VEHICLE',
    `license_expiry` DATE NOT NULL,
    `employment_status` ENUM('ACTIVE', 'ON_LEAVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
    `hire_date` DATE NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 4: Route
-- Public transit lines with source, destination, distance, and base fare.
-- ----------------------------------------------------------------------------
CREATE TABLE `Route` (
    `route_id` INT AUTO_INCREMENT PRIMARY KEY,
    `route_code` VARCHAR(20) NOT NULL UNIQUE,
    `route_name` VARCHAR(150) NOT NULL,
    `source` VARCHAR(100) NOT NULL,
    `destination` VARCHAR(100) NOT NULL,
    `distance_km` DECIMAL(6,2) NOT NULL,
    `estimated_duration_minutes` INT NOT NULL,
    `base_fare` DECIMAL(8,2) NOT NULL DEFAULT 10.00,
    `status` ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `chk_route_distance` CHECK (`distance_km` > 0),
    CONSTRAINT `chk_route_duration` CHECK (`estimated_duration_minutes` > 0),
    CONSTRAINT `chk_route_base_fare` CHECK (`base_fare` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 5: Stop
-- Physical bus stops and passenger boarding locations with coordinates.
-- ----------------------------------------------------------------------------
CREATE TABLE `Stop` (
    `stop_id` INT AUTO_INCREMENT PRIMARY KEY,
    `stop_code` VARCHAR(20) NOT NULL UNIQUE,
    `stop_name` VARCHAR(100) NOT NULL,
    `locality` VARCHAR(100) NOT NULL,
    `latitude` DECIMAL(9,6) NULL,
    `longitude` DECIMAL(9,6) NULL,
    `accessibility_available` BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT `chk_stop_lat` CHECK (`latitude` IS NULL OR (`latitude` BETWEEN -90.000000 AND 90.000000)),
    CONSTRAINT `chk_stop_lon` CHECK (`longitude` IS NULL OR (`longitude` BETWEEN -180.000000 AND 180.000000))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 6: RouteStop (Junction Table)
-- Resolves Many-to-Many relationship between Route and Stop in 3NF.
-- Defines stop sequences, cumulative distance, and travel time from start.
-- ----------------------------------------------------------------------------
CREATE TABLE `RouteStop` (
    `route_id` INT NOT NULL,
    `stop_id` INT NOT NULL,
    `stop_sequence` INT NOT NULL,
    `distance_from_start_km` DECIMAL(6,2) NOT NULL DEFAULT 0.00,
    `estimated_minutes_from_start` INT NOT NULL DEFAULT 0,
    PRIMARY KEY (`route_id`, `stop_sequence`),
    CONSTRAINT `uq_routestop_stop` UNIQUE (`route_id`, `stop_id`),
    CONSTRAINT `chk_stop_sequence` CHECK (`stop_sequence` > 0),
    CONSTRAINT `chk_dist_from_start` CHECK (`distance_from_start_km` >= 0),
    CONSTRAINT `chk_min_from_start` CHECK (`estimated_minutes_from_start` >= 0),
    CONSTRAINT `fk_routestop_route` FOREIGN KEY (`route_id`)
        REFERENCES `Route` (`route_id`)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_routestop_stop` FOREIGN KEY (`stop_id`)
        REFERENCES `Stop` (`stop_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 7: Schedule
-- Planned timetable linking a Route, Bus, and Driver to departure/arrival times.
-- ----------------------------------------------------------------------------
CREATE TABLE `Schedule` (
    `schedule_id` INT AUTO_INCREMENT PRIMARY KEY,
    `route_id` INT NOT NULL,
    `bus_id` INT NOT NULL,
    `driver_id` INT NOT NULL,
    `departure_time` TIME NOT NULL,
    `arrival_time` TIME NOT NULL,
    `operating_days` VARCHAR(50) NOT NULL DEFAULT 'MON,TUE,WED,THU,FRI,SAT,SUN',
    `effective_from` DATE NOT NULL,
    `effective_to` DATE NULL,
    `status` ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `chk_schedule_time` CHECK (`arrival_time` > `departure_time`),
    CONSTRAINT `fk_schedule_route` FOREIGN KEY (`route_id`)
        REFERENCES `Route` (`route_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_schedule_bus` FOREIGN KEY (`bus_id`)
        REFERENCES `Bus` (`bus_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_schedule_driver` FOREIGN KEY (`driver_id`)
        REFERENCES `Driver` (`driver_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 8: Trip
-- Specific operational instance of a Schedule run on a designated date.
-- ----------------------------------------------------------------------------
CREATE TABLE `Trip` (
    `trip_id` INT AUTO_INCREMENT PRIMARY KEY,
    `schedule_id` INT NOT NULL,
    `service_date` DATE NOT NULL,
    `actual_start` DATETIME NULL,
    `actual_end` DATETIME NULL,
    `status` ENUM('SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'DELAYED', 'CANCELLED') NOT NULL DEFAULT 'SCHEDULED',
    `remarks` TEXT NULL,
    CONSTRAINT `uq_trip_schedule_date` UNIQUE (`schedule_id`, `service_date`),
    CONSTRAINT `chk_trip_actual_times` CHECK (`actual_end` IS NULL OR `actual_start` IS NULL OR `actual_end` >= `actual_start`),
    CONSTRAINT `fk_trip_schedule` FOREIGN KEY (`schedule_id`)
        REFERENCES `Schedule` (`schedule_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 9: Passenger
-- Registered passengers and synthetic commuter accounts.
-- ----------------------------------------------------------------------------
CREATE TABLE `Passenger` (
    `passenger_id` INT AUTO_INCREMENT PRIMARY KEY,
    `passenger_code` VARCHAR(20) NOT NULL UNIQUE,
    `passenger_name` VARCHAR(100) NOT NULL,
    `phone` VARCHAR(20) NULL,
    `email` VARCHAR(100) NULL,
    `registration_date` DATE NOT NULL,
    `passenger_category` ENUM('REGULAR', 'STUDENT', 'SENIOR', 'OTHER') NOT NULL DEFAULT 'REGULAR'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 10: Ticket
-- Confirmed and historical transit tickets issued for passenger trips.
-- ----------------------------------------------------------------------------
CREATE TABLE `Ticket` (
    `ticket_id` INT AUTO_INCREMENT PRIMARY KEY,
    `ticket_number` VARCHAR(30) NOT NULL UNIQUE,
    `trip_id` INT NOT NULL,
    `passenger_id` INT NOT NULL,
    `fare` DECIMAL(8,2) NOT NULL,
    `booking_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `travel_status` ENUM('BOOKED', 'USED', 'CANCELLED', 'REFUNDED') NOT NULL DEFAULT 'BOOKED',
    `payment_method` ENUM('CASH', 'UPI', 'CARD', 'OTHER') NOT NULL DEFAULT 'UPI',
    CONSTRAINT `chk_ticket_fare` CHECK (`fare` >= 0),
    CONSTRAINT `fk_ticket_trip` FOREIGN KEY (`trip_id`)
        REFERENCES `Trip` (`trip_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_ticket_passenger` FOREIGN KEY (`passenger_id`)
        REFERENCES `Passenger` (`passenger_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 11: Delay
-- Granular delay incidents logged at specific stops during a trip.
-- ----------------------------------------------------------------------------
CREATE TABLE `Delay` (
    `delay_id` INT AUTO_INCREMENT PRIMARY KEY,
    `trip_id` INT NOT NULL,
    `stop_id` INT NOT NULL,
    `delay_minutes` INT NOT NULL,
    `reason` VARCHAR(255) NOT NULL,
    `recorded_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `severity` ENUM('MINOR', 'MODERATE', 'MAJOR') NOT NULL DEFAULT 'MINOR',
    CONSTRAINT `chk_delay_minutes` CHECK (`delay_minutes` >= 0),
    CONSTRAINT `fk_delay_trip` FOREIGN KEY (`trip_id`)
        REFERENCES `Trip` (`trip_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT `fk_delay_stop` FOREIGN KEY (`stop_id`)
        REFERENCES `Stop` (`stop_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 12: Maintenance
-- Vehicle maintenance records, scheduled servicing, repairs, cost and downtime.
-- ----------------------------------------------------------------------------
CREATE TABLE `Maintenance` (
    `maintenance_id` INT AUTO_INCREMENT PRIMARY KEY,
    `bus_id` INT NOT NULL,
    `service_date` DATE NOT NULL,
    `maintenance_type` ENUM('ROUTINE', 'REPAIR', 'INSPECTION', 'EMERGENCY') NOT NULL,
    `description` TEXT NOT NULL,
    `cost` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    `downtime_hours` DECIMAL(6,2) NOT NULL DEFAULT 0.00,
    `status` ENUM('SCHEDULED', 'IN_PROGRESS', 'COMPLETED') NOT NULL DEFAULT 'SCHEDULED',
    `completion_date` DATE NULL,
    CONSTRAINT `chk_maint_cost` CHECK (`cost` >= 0),
    CONSTRAINT `chk_maint_downtime` CHECK (`downtime_hours` >= 0),
    CONSTRAINT `fk_maintenance_bus` FOREIGN KEY (`bus_id`)
        REFERENCES `Bus` (`bus_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- TABLE 13: ServiceIncident
-- Unplanned service disruptions (breakdowns, traffic gridlock, weather).
-- ----------------------------------------------------------------------------
CREATE TABLE `ServiceIncident` (
    `incident_id` INT AUTO_INCREMENT PRIMARY KEY,
    `trip_id` INT NOT NULL,
    `incident_type` ENUM('BREAKDOWN', 'ACCIDENT', 'TRAFFIC', 'WEATHER', 'OTHER') NOT NULL,
    `description` TEXT NOT NULL,
    `severity` ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM',
    `reported_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `resolution_status` ENUM('OPEN', 'INVESTIGATING', 'RESOLVED') NOT NULL DEFAULT 'OPEN',
    CONSTRAINT `fk_incident_trip` FOREIGN KEY (`trip_id`)
        REFERENCES `Trip` (`trip_id`)
        ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SELECT 'Successfully created all 13 core database tables with constraints and referential integrity.' AS status_message;
