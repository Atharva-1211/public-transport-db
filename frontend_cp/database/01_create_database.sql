-- ============================================================================
-- SCRIPT 01: DATABASE CREATION & USER PERMISSIONS
-- Project: Intelligent Public Transport Management System (DBMS Course Project)
-- Database: public_transport_db
-- Storage Engine: InnoDB | Character Set: utf8mb4 | Collation: utf8mb4_unicode_ci
-- ============================================================================

-- Create the database if it doesn't already exist
CREATE DATABASE IF NOT EXISTS `public_transport_db`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `public_transport_db`;

-- Optional / Recommended: Create dedicated application user
-- (Run the following block as MySQL 'root' user in MySQL Workbench or CLI)
-- ----------------------------------------------------------------------------
-- CREATE USER IF NOT EXISTS 'transport_app'@'localhost' IDENTIFIED BY 'Transit@2026';
-- GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `public_transport_db`.* TO 'transport_app'@'localhost';
-- FLUSH PRIVILEGES;
-- ----------------------------------------------------------------------------

SELECT 'Database public_transport_db created or verified successfully.' AS status_message;
