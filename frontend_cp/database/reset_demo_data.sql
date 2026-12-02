-- ============================================================================
-- SCRIPT: RESET DEMO DATA
-- Project: Intelligent Public Transport Management System
-- Database: public_transport_db
-- Purpose: Resets all transactional and operational data back to the clean,
--          deterministic baseline dataset without dropping tables or routines.
-- ============================================================================

USE `public_transport_db`;

SELECT 'Starting database sample data reset...' AS status_message;

-- Disable foreign key checks to enable rapid, safe table truncation
SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE `ServiceIncident`;
TRUNCATE TABLE `Delay`;
TRUNCATE TABLE `Ticket`;
TRUNCATE TABLE `Passenger`;
TRUNCATE TABLE `Maintenance`;
TRUNCATE TABLE `Trip`;
TRUNCATE TABLE `Schedule`;
TRUNCATE TABLE `RouteStop`;
TRUNCATE TABLE `Stop`;
TRUNCATE TABLE `Route`;
TRUNCATE TABLE `Driver`;
TRUNCATE TABLE `Bus`;
TRUNCATE TABLE `Depot`;

SET FOREIGN_KEY_CHECKS = 1;

-- Now re-execute 03_insert_sample_data.sql to reload the baseline dataset!
-- In MySQL Workbench: Run database/03_insert_sample_data.sql
-- In Python / Dashboard: Click "Reset Demo Data" under Settings / SQL Lab
SELECT 'All 13 tables truncated successfully. Now run 03_insert_sample_data.sql to repopulate.' AS status_message;
