"""
Schedule Service Module
Manages timetables, bus-driver pairings, and operating calendars.
"""

from datetime import date, time
from typing import Any, Dict, List, Optional
from config.database import execute_dml, execute_query, execute_scalar
from utils.validators import validate_driver_license_expiry, validate_schedule_times


def get_all_schedules(route_id: Optional[int] = None, active_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieves schedule details from vw_route_schedule_details."""
    sql = "SELECT * FROM vw_route_schedule_details WHERE 1=1"
    params = []
    if route_id:
        sql += " AND route_id = %s"
        params.append(route_id)
    if active_only:
        sql += " AND schedule_status = 'ACTIVE'"
    sql += " ORDER BY departure_time ASC"
    return execute_query(sql, tuple(params) if params else None)


def create_schedule(
    route_id: int,
    bus_id: int,
    driver_id: int,
    dep_time: time,
    arr_time: time,
    operating_days: str = "MON,TUE,WED,THU,FRI,SAT,SUN",
    effective_from: Optional[date] = None,
    effective_to: Optional[date] = None,
    status: str = "ACTIVE",
) -> int:
    """Creates a new timetable schedule with vehicle, driver, and time validation."""
    # 1. Validate times
    ok, err = validate_schedule_times(dep_time, arr_time)
    if not ok:
        raise ValueError(err)

    # 2. Check driver license expiry & status
    driver_info = execute_query(
        "SELECT driver_name, license_expiry, employment_status FROM Driver WHERE driver_id = %s",
        (driver_id,),
    )
    if not driver_info:
        raise ValueError("Selected driver does not exist.")
    driver = driver_info[0]
    if driver["employment_status"] != "ACTIVE":
        raise ValueError(f"Driver '{driver['driver_name']}' is not active ({driver['employment_status']}).")

    ok, err = validate_driver_license_expiry(driver["license_expiry"])
    if not ok:
        raise ValueError(err)

    # 3. Check bus status
    bus_info = execute_query(
        "SELECT registration_no, status FROM Bus WHERE bus_id = %s",
        (bus_id,),
    )
    if not bus_info:
        raise ValueError("Selected bus does not exist.")
    bus = bus_info[0]
    if bus["status"] == "INACTIVE":
        raise ValueError(f"Bus '{bus['registration_no']}' is marked INACTIVE and cannot be scheduled.")

    sql = """
        INSERT INTO Schedule (
            route_id, bus_id, driver_id, departure_time, arrival_time, 
            operating_days, effective_from, effective_to, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    eff_from_str = str(effective_from or date.today())
    eff_to_str = str(effective_to) if effective_to else None
    return execute_dml(
        sql,
        (
            route_id,
            bus_id,
            driver_id,
            str(dep_time),
            str(arr_time),
            operating_days,
            eff_from_str,
            eff_to_str,
            status,
        ),
    )


def update_schedule_status(schedule_id: int, status: str) -> int:
    """Activates or deactivates a schedule."""
    sql = "UPDATE Schedule SET status = %s WHERE schedule_id = %s"
    return execute_dml(sql, (status, schedule_id))
