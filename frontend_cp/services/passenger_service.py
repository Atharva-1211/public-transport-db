"""
Passenger Management Service
Handles commuter accounts, registration, and personal travel logs.
"""

from datetime import date
from typing import Any, Dict, List, Optional
from config.database import execute_dml, execute_query, execute_scalar
from utils.validators import validate_email, validate_phone


def get_all_passengers(search_query: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves passengers with optional search filter."""
    sql = """
        SELECT 
            p.passenger_id,
            p.passenger_code,
            p.passenger_name,
            p.phone,
            p.email,
            p.registration_date,
            p.passenger_category,
            COUNT(tk.ticket_id) AS total_tickets
        FROM Passenger p
        LEFT JOIN Ticket tk ON p.passenger_id = tk.passenger_id
        WHERE 1=1
    """
    params = []
    if search_query and search_query.strip():
        sql += " AND (p.passenger_name LIKE %s OR p.passenger_code LIKE %s OR p.phone LIKE %s)"
        pattern = f"%{search_query.strip()}%"
        params.extend([pattern, pattern, pattern])

    sql += " GROUP BY p.passenger_id, p.passenger_code, p.passenger_name, p.phone, p.email, " \
           "p.registration_date, p.passenger_category ORDER BY p.passenger_id ASC"
    return execute_query(sql, tuple(params) if params else None)


def get_passenger_by_id(passenger_id: int) -> Optional[Dict[str, Any]]:
    """Fetches details for a single passenger."""
    sql = "SELECT * FROM Passenger WHERE passenger_id = %s"
    rows = execute_query(sql, (passenger_id,))
    return rows[0] if rows else None


def register_passenger(
    name: str,
    phone: Optional[str] = None,
    email: Optional[str] = None,
    category: str = "REGULAR",
) -> int:
    """Registers a new commuter passenger account."""
    ok, err = validate_phone(phone)
    if not ok:
        raise ValueError(err)

    ok, err = validate_email(email)
    if not ok:
        raise ValueError(err)

    # Generate sequential unique passenger code
    next_id = execute_scalar("SELECT COALESCE(MAX(passenger_id), 0) + 1 FROM Passenger")
    passenger_code = f"PASS{next_id:03d}"

    sql = """
        INSERT INTO Passenger (passenger_code, passenger_name, phone, email, registration_date, passenger_category)
        VALUES (%s, %s, %s, %s, CURDATE(), %s)
    """
    return execute_dml(sql, (passenger_code, name.strip(), phone.strip() if phone else None, email.strip() if email else None, category))


def get_passenger_ticket_history(passenger_id: int) -> List[Dict[str, Any]]:
    """Retrieves all tickets issued to a specific commuter."""
    sql = """
        SELECT 
            tk.ticket_id,
            tk.ticket_number,
            t.service_date,
            r.route_code,
            r.route_name,
            sc.departure_time,
            sc.arrival_time,
            b.registration_no AS bus_registration_no,
            tk.fare,
            tk.booking_time,
            tk.travel_status,
            tk.payment_method
        FROM Ticket tk
        INNER JOIN Trip t ON tk.trip_id = t.trip_id
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Bus b ON sc.bus_id = b.bus_id
        WHERE tk.passenger_id = %s
        ORDER BY tk.booking_time DESC
    """
    return execute_query(sql, (passenger_id,))
