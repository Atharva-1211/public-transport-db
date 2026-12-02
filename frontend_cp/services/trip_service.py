"""
Trip & Operational Dispatch Service
Tracks active service runs, actual timestamps, delays, and incidents.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from config.database import execute_dml, execute_query, execute_scalar
from utils.validators import validate_trip_times


def get_all_trips(
    service_date: Optional[str] = None,
    status: Optional[str] = None,
    route_id: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Retrieves operational trips with joined timetable, vehicle, and crew metadata."""
    sql = """
        SELECT 
            t.trip_id,
            t.service_date,
            t.status,
            t.actual_start,
            t.actual_end,
            t.remarks,
            sc.schedule_id,
            sc.departure_time,
            sc.arrival_time,
            r.route_id,
            r.route_code,
            r.route_name,
            b.bus_id,
            b.registration_no,
            b.capacity AS bus_capacity,
            dr.driver_id,
            dr.driver_name,
            COUNT(DISTINCT tk.ticket_id) AS tickets_count
        FROM Trip t
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Bus b ON sc.bus_id = b.bus_id
        INNER JOIN Driver dr ON sc.driver_id = dr.driver_id
        LEFT JOIN Ticket tk ON t.trip_id = tk.trip_id AND tk.travel_status IN ('BOOKED', 'USED')
        WHERE 1=1
    """
    params = []
    if service_date:
        sql += " AND t.service_date = %s"
        params.append(service_date)
    if status:
        sql += " AND t.status = %s"
        params.append(status)
    if route_id:
        sql += " AND r.route_id = %s"
        params.append(route_id)

    sql += " GROUP BY t.trip_id, t.service_date, t.status, t.actual_start, t.actual_end, t.remarks, " \
           "sc.schedule_id, sc.departure_time, sc.arrival_time, r.route_id, r.route_code, r.route_name, " \
           "b.bus_id, b.registration_no, b.capacity, dr.driver_id, dr.driver_name " \
           "ORDER BY t.service_date DESC, sc.departure_time ASC"
    return execute_query(sql, tuple(params) if params else None)


def get_trip_by_id(trip_id: int) -> Optional[Dict[str, Any]]:
    """Fetches full operational details of a specific trip."""
    sql = """
        SELECT 
            t.trip_id,
            t.service_date,
            t.status,
            t.actual_start,
            t.actual_end,
            t.remarks,
            sc.schedule_id,
            sc.departure_time,
            sc.arrival_time,
            r.route_id,
            r.route_code,
            r.route_name,
            r.base_fare,
            b.bus_id,
            b.registration_no,
            b.capacity AS bus_capacity,
            dr.driver_name
        FROM Trip t
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Bus b ON sc.bus_id = b.bus_id
        INNER JOIN Driver dr ON sc.driver_id = dr.driver_id
        WHERE t.trip_id = %s
    """
    rows = execute_query(sql, (trip_id,))
    return rows[0] if rows else None


def create_trip(schedule_id: int, service_date: str) -> int:
    """Instantiates a planned trip for a date, preventing duplicate runs."""
    # Check if duplicate trip already exists for this schedule and date
    exists = execute_scalar(
        "SELECT COUNT(*) FROM Trip WHERE schedule_id = %s AND service_date = %s",
        (schedule_id, service_date),
    )
    if exists and exists > 0:
        raise ValueError(f"Trip for schedule #{schedule_id} on date {service_date} already exists.")

    sql = """
        INSERT INTO Trip (schedule_id, service_date, status, remarks)
        VALUES (%s, %s, 'SCHEDULED', 'Created from operational timetable')
    """
    return execute_dml(sql, (schedule_id, service_date))


def update_trip_status(
    trip_id: int,
    status: str,
    actual_start: Optional[str] = None,
    actual_end: Optional[str] = None,
    remarks: Optional[str] = None,
) -> int:
    """Updates live operational status and logs real start/end timestamps."""
    if actual_start and actual_end:
        try:
            dt_start = datetime.strptime(actual_start, "%Y-%m-%d %H:%M:%S")
            dt_end = datetime.strptime(actual_end, "%Y-%m-%d %H:%M:%S")
            ok, err = validate_trip_times(dt_start, dt_end)
            if not ok:
                raise ValueError(err)
        except ValueError as e:
            if "Actual trip completion time" in str(e):
                raise e

    sql = """
        UPDATE Trip
        SET status = %s,
            actual_start = %s,
            actual_end = %s,
            remarks = %s
        WHERE trip_id = %s
    """
    return execute_dml(sql, (status, actual_start or None, actual_end or None, remarks, trip_id))


# ----------------------------------------------------------------------------
# DELAYS AND INCIDENTS
# ----------------------------------------------------------------------------

def get_trip_delays(trip_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Retrieves recorded delays."""
    sql = """
        SELECT 
            d.delay_id,
            d.trip_id,
            t.service_date,
            r.route_code,
            s.stop_name,
            s.locality,
            d.delay_minutes,
            d.reason,
            d.recorded_at,
            d.severity
        FROM Delay d
        INNER JOIN Trip t ON d.trip_id = t.trip_id
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Stop s ON d.stop_id = s.stop_id
    """
    params = []
    if trip_id:
        sql += " WHERE d.trip_id = %s"
        params.append(trip_id)
    sql += " ORDER BY d.recorded_at DESC"
    return execute_query(sql, tuple(params) if params else None)


def record_delay(
    trip_id: int,
    stop_id: int,
    delay_minutes: int,
    reason: str,
    severity: str = "MINOR",
) -> int:
    """Logs an operational delay at a specific stop."""
    if delay_minutes < 0:
        raise ValueError("Delay duration cannot be negative.")

    sql = """
        INSERT INTO Delay (trip_id, stop_id, delay_minutes, reason, severity)
        VALUES (%s, %s, %s, %s, %s)
    """
    return execute_dml(sql, (trip_id, stop_id, delay_minutes, reason.strip(), severity))


def get_service_incidents(status: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves service incident reports."""
    sql = """
        SELECT 
            inc.incident_id,
            inc.trip_id,
            t.service_date,
            r.route_code,
            r.route_name,
            b.registration_no,
            dr.driver_name,
            inc.incident_type,
            inc.description,
            inc.severity,
            inc.reported_at,
            inc.resolution_status
        FROM ServiceIncident inc
        INNER JOIN Trip t ON inc.trip_id = t.trip_id
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Bus b ON sc.bus_id = b.bus_id
        INNER JOIN Driver dr ON sc.driver_id = dr.driver_id
    """
    params = []
    if status:
        sql += " WHERE inc.resolution_status = %s"
        params.append(status)
    sql += " ORDER BY inc.reported_at DESC"
    return execute_query(sql, tuple(params) if params else None)


def record_incident(
    trip_id: int,
    incident_type: str,
    description: str,
    severity: str = "MEDIUM",
) -> int:
    """Logs an unplanned service disruption incident."""
    sql = """
        INSERT INTO ServiceIncident (trip_id, incident_type, description, severity, resolution_status)
        VALUES (%s, %s, %s, %s, 'OPEN')
    """
    return execute_dml(sql, (trip_id, incident_type, description.strip(), severity))


def update_incident_status(incident_id: int, status: str) -> int:
    """Updates incident resolution state (OPEN, INVESTIGATING, RESOLVED)."""
    sql = "UPDATE ServiceIncident SET resolution_status = %s WHERE incident_id = %s"
    return execute_dml(sql, (status, incident_id))
