"""
Bus & Depot Service Module
Handles fleet management, depot allocation, and driver records.
"""

from typing import Any, Dict, List, Optional
from config.database import execute_dml, execute_query, execute_scalar
from utils.validators import (
    validate_bus_registration,
    validate_driver_license_expiry,
    validate_phone,
    validate_positive_integer,
)


def get_all_depots() -> List[Dict[str, Any]]:
    """Retrieves all transit depots."""
    sql = """
        SELECT depot_id, depot_name, location, contact_number, capacity, created_at
        FROM Depot
        ORDER BY depot_id ASC
    """
    return execute_query(sql)


def add_depot(name: str, location: str, contact: str, capacity: int) -> int:
    """Inserts a new depot after validating capacity."""
    ok, err = validate_positive_integer(capacity, "Depot Capacity")
    if not ok:
        raise ValueError(err)

    sql = """
        INSERT INTO Depot (depot_name, location, contact_number, capacity)
        VALUES (%s, %s, %s, %s)
    """
    return execute_dml(sql, (name.strip(), location.strip(), contact.strip() if contact else None, capacity))


def get_all_buses() -> List[Dict[str, Any]]:
    """Retrieves all buses with their stationed depot details."""
    sql = """
        SELECT 
            b.bus_id,
            b.registration_no,
            b.bus_model,
            b.capacity,
            b.status,
            b.depot_id,
            d.depot_name,
            d.location AS depot_location,
            b.purchase_date
        FROM Bus b
        INNER JOIN Depot d ON b.depot_id = d.depot_id
        ORDER BY b.bus_id ASC
    """
    return execute_query(sql)


def get_bus_availability_overview() -> List[Dict[str, Any]]:
    """Retrieves fleet availability view with maintenance blockers."""
    sql = "SELECT * FROM vw_bus_availability ORDER BY bus_id ASC"
    return execute_query(sql)


def get_available_buses() -> List[Dict[str, Any]]:
    """Retrieves buses that are currently AVAILABLE and have no active maintenance."""
    sql = """
        SELECT 
            b.bus_id,
            b.registration_no,
            b.bus_model,
            b.capacity,
            b.depot_id,
            d.depot_name
        FROM Bus b
        INNER JOIN Depot d ON b.depot_id = d.depot_id
        WHERE b.status = 'AVAILABLE'
          AND b.bus_id NOT IN (
              SELECT DISTINCT bus_id 
              FROM Maintenance 
              WHERE status IN ('SCHEDULED', 'IN_PROGRESS')
          )
        ORDER BY b.registration_no ASC
    """
    return execute_query(sql)


def add_bus(
    reg_no: str,
    model: str,
    capacity: int,
    depot_id: int,
    purchase_date: Optional[str] = None,
    status: str = "AVAILABLE",
) -> int:
    """Validates and registers a new bus into the fleet."""
    ok, err = validate_bus_registration(reg_no)
    if not ok:
        raise ValueError(err)

    ok, err = validate_positive_integer(capacity, "Bus Seating Capacity")
    if not ok:
        raise ValueError(err)

    sql = """
        INSERT INTO Bus (registration_no, bus_model, capacity, status, depot_id, purchase_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    return execute_dml(sql, (reg_no.strip().upper(), model.strip(), capacity, status, depot_id, purchase_date or None))


def update_bus(
    bus_id: int,
    reg_no: str,
    model: str,
    capacity: int,
    depot_id: int,
    status: str,
) -> int:
    """Updates bus vehicle attributes and status."""
    ok, err = validate_bus_registration(reg_no)
    if not ok:
        raise ValueError(err)

    ok, err = validate_positive_integer(capacity, "Bus Seating Capacity")
    if not ok:
        raise ValueError(err)

    sql = """
        UPDATE Bus 
        SET registration_no = %s,
            bus_model = %s,
            capacity = %s,
            depot_id = %s,
            status = %s
        WHERE bus_id = %s
    """
    return execute_dml(sql, (reg_no.strip().upper(), model.strip(), capacity, depot_id, status, bus_id))


# ----------------------------------------------------------------------------
# DRIVER MANAGEMENT
# ----------------------------------------------------------------------------

def get_all_drivers() -> List[Dict[str, Any]]:
    """Retrieves all drivers with employment status and license validity."""
    sql = """
        SELECT 
            driver_id,
            employee_code,
            driver_name,
            phone,
            license_number,
            license_category,
            license_expiry,
            DATEDIFF(license_expiry, CURDATE()) AS days_until_expiry,
            employment_status,
            hire_date
        FROM Driver
        ORDER BY driver_id ASC
    """
    return execute_query(sql)


def get_eligible_drivers() -> List[Dict[str, Any]]:
    """Retrieves active drivers whose licenses are NOT expired."""
    sql = """
        SELECT 
            driver_id,
            employee_code,
            driver_name,
            phone,
            license_number,
            license_expiry
        FROM Driver
        WHERE employment_status = 'ACTIVE'
          AND license_expiry >= CURDATE()
        ORDER BY driver_name ASC
    """
    return execute_query(sql)


def add_driver(
    employee_code: str,
    name: str,
    phone: str,
    license_no: str,
    license_cat: str,
    license_expiry: str,
    employment_status: str,
    hire_date: str,
) -> int:
    """Adds a new driver with validation."""
    ok, err = validate_phone(phone)
    if not ok:
        raise ValueError(err)

    sql = """
        INSERT INTO Driver (
            employee_code, driver_name, phone, license_number, 
            license_category, license_expiry, employment_status, hire_date
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    return execute_dml(
        sql,
        (
            employee_code.strip().upper(),
            name.strip(),
            phone.strip() if phone else None,
            license_no.strip().upper(),
            license_cat,
            license_expiry,
            employment_status,
            hire_date,
        ),
    )


def update_driver(
    driver_id: int,
    name: str,
    phone: str,
    license_expiry: str,
    employment_status: str,
) -> int:
    """Updates driver contact and employment status."""
    ok, err = validate_phone(phone)
    if not ok:
        raise ValueError(err)

    sql = """
        UPDATE Driver
        SET driver_name = %s,
            phone = %s,
            license_expiry = %s,
            employment_status = %s
        WHERE driver_id = %s
    """
    return execute_dml(sql, (name.strip(), phone.strip() if phone else None, license_expiry, employment_status, driver_id))
