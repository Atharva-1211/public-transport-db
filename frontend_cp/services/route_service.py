"""
Route & Stop Management Service
Handles transit lines, bus stop inventory, and sequence ordering.
"""

from typing import Any, Dict, List, Optional
from config.database import execute_dml, execute_query, execute_scalar
from utils.validators import (
    validate_coordinates,
    validate_non_negative_number,
    validate_positive_integer,
)


def get_all_routes(active_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieves public transit routes."""
    sql = """
        SELECT 
            route_id,
            route_code,
            route_name,
            source,
            destination,
            distance_km,
            estimated_duration_minutes,
            base_fare,
            status,
            created_at
        FROM Route
    """
    if active_only:
        sql += " WHERE status = 'ACTIVE'"
    sql += " ORDER BY route_code ASC"
    return execute_query(sql)


def get_route_by_id(route_id: int) -> Optional[Dict[str, Any]]:
    """Fetches a specific route by primary key."""
    sql = "SELECT * FROM Route WHERE route_id = %s"
    rows = execute_query(sql, (route_id,))
    return rows[0] if rows else None


def add_route(
    code: str,
    name: str,
    source: str,
    destination: str,
    distance_km: float,
    duration_mins: int,
    base_fare: float,
    status: str = "ACTIVE",
) -> int:
    """Creates a new route with data validation."""
    if distance_km <= 0:
        raise ValueError("Route distance must be greater than zero.")
    if duration_mins <= 0:
        raise ValueError("Estimated duration must be greater than zero.")
    if base_fare < 0:
        raise ValueError("Base fare cannot be negative.")

    sql = """
        INSERT INTO Route (
            route_code, route_name, source, destination, 
            distance_km, estimated_duration_minutes, base_fare, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    return execute_dml(
        sql,
        (
            code.strip().upper(),
            name.strip(),
            source.strip(),
            destination.strip(),
            distance_km,
            duration_mins,
            base_fare,
            status,
        ),
    )


def update_route(
    route_id: int,
    name: str,
    source: str,
    destination: str,
    distance_km: float,
    duration_mins: int,
    base_fare: float,
    status: str,
) -> int:
    """Updates route parameters and active status."""
    if distance_km <= 0:
        raise ValueError("Route distance must be greater than zero.")
    if duration_mins <= 0:
        raise ValueError("Estimated duration must be greater than zero.")
    if base_fare < 0:
        raise ValueError("Base fare cannot be negative.")

    sql = """
        UPDATE Route
        SET route_name = %s,
            source = %s,
            destination = %s,
            distance_km = %s,
            estimated_duration_minutes = %s,
            base_fare = %s,
            status = %s
        WHERE route_id = %s
    """
    return execute_dml(
        sql,
        (name.strip(), source.strip(), destination.strip(), distance_km, duration_mins, base_fare, status, route_id),
    )


# ----------------------------------------------------------------------------
# STOP INVENTORY & ROUTESTOP JUNCTION OPERATIONS
# ----------------------------------------------------------------------------

def get_all_stops() -> List[Dict[str, Any]]:
    """Retrieves all designated bus stops."""
    sql = """
        SELECT 
            stop_id,
            stop_code,
            stop_name,
            locality,
            latitude,
            longitude,
            accessibility_available
        FROM Stop
        ORDER BY stop_name ASC
    """
    return execute_query(sql)


def add_stop(
    code: str,
    name: str,
    locality: str,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    accessible: bool = True,
) -> int:
    """Adds a new physical bus stop with coordinates validation."""
    ok, err = validate_coordinates(latitude, longitude)
    if not ok:
        raise ValueError(err)

    sql = """
        INSERT INTO Stop (stop_code, stop_name, locality, latitude, longitude, accessibility_available)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    return execute_dml(sql, (code.strip().upper(), name.strip(), locality.strip(), latitude, longitude, accessible))


def get_route_stops(route_id: int) -> List[Dict[str, Any]]:
    """Fetches ordered stop sequence for a route from vw_route_stop_details."""
    sql = """
        SELECT 
            stop_sequence,
            stop_id,
            stop_code,
            stop_name,
            locality,
            latitude,
            longitude,
            accessibility_available,
            distance_from_start_km,
            estimated_minutes_from_start
        FROM vw_route_stop_details
        WHERE route_id = %s
        ORDER BY stop_sequence ASC
    """
    return execute_query(sql, (route_id,))


def add_stop_to_route(
    route_id: int,
    stop_id: int,
    sequence: int,
    distance_km: float,
    minutes: int,
) -> int:
    """Associates a stop with a route sequence in the RouteStop junction table."""
    ok, err = validate_positive_integer(sequence, "Stop Sequence")
    if not ok:
        raise ValueError(err)

    if distance_km < 0:
        raise ValueError("Distance from start cannot be negative.")
    if minutes < 0:
        raise ValueError("Minutes from start cannot be negative.")

    # Check for duplicate stop on the route
    existing_stop = execute_scalar(
        "SELECT COUNT(*) FROM RouteStop WHERE route_id = %s AND stop_id = %s",
        (route_id, stop_id),
    )
    if existing_stop and existing_stop > 0:
        raise ValueError("This stop is already part of the route itinerary.")

    # Check for duplicate sequence number
    existing_seq = execute_scalar(
        "SELECT COUNT(*) FROM RouteStop WHERE route_id = %s AND stop_sequence = %s",
        (route_id, sequence),
    )
    if existing_seq and existing_seq > 0:
        raise ValueError(f"Stop sequence #{sequence} is already occupied on this route.")

    sql = """
        INSERT INTO RouteStop (route_id, stop_id, stop_sequence, distance_from_start_km, estimated_minutes_from_start)
        VALUES (%s, %s, %s, %s, %s)
    """
    return execute_dml(sql, (route_id, stop_id, sequence, distance_km, minutes))


def remove_stop_from_route(route_id: int, stop_id: int) -> int:
    """Removes a stop from a route sequence."""
    sql = "DELETE FROM RouteStop WHERE route_id = %s AND stop_id = %s"
    return execute_dml(sql, (route_id, stop_id))
