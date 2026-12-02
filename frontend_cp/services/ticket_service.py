"""
Ticketing & Commercial Transaction Service
Implements ACID-compliant ticket reservation with concurrency locks and capacity checks.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from config.database import execute_dml, execute_query, execute_scalar, get_connection


def get_trip_capacity_status(trip_id: int) -> Dict[str, Any]:
    """Calculates real-time seat availability for an operational trip."""
    sql = """
        SELECT 
            t.trip_id,
            t.service_date,
            t.status AS trip_status,
            r.route_id,
            r.route_code,
            r.route_name,
            r.base_fare,
            b.bus_id,
            b.registration_no,
            b.capacity AS total_capacity,
            COUNT(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN 1 END) AS booked_count
        FROM Trip t
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Bus b ON sc.bus_id = b.bus_id
        LEFT JOIN Ticket tk ON t.trip_id = tk.trip_id
        WHERE t.trip_id = %s
        GROUP BY t.trip_id, t.service_date, t.status, r.route_id, r.route_code, r.route_name, r.base_fare, b.bus_id, b.registration_no, b.capacity
    """
    rows = execute_query(sql, (trip_id,))
    if not rows:
        raise ValueError(f"Trip #{trip_id} not found.")

    res = rows[0]
    total_cap = res["total_capacity"]
    booked = res["booked_count"]
    res["remaining_seats"] = max(0, total_cap - booked)
    res["is_full"] = res["remaining_seats"] == 0
    return res


def book_ticket(
    trip_id: int,
    passenger_id: int,
    payment_method: str = "UPI",
    custom_fare: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Executes an ACID-compliant ticket booking transaction.
    Uses pessimistic row locking (FOR UPDATE) to prevent concurrent overbooking.
    """
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            # 1. Lock the Trip and Bus row for concurrency control
            lock_sql = """
                SELECT 
                    t.trip_id,
                    t.service_date,
                    t.status AS trip_status,
                    b.capacity AS bus_capacity,
                    r.base_fare
                FROM Trip t
                INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
                INNER JOIN Route r ON sc.route_id = r.route_id
                INNER JOIN Bus b ON sc.bus_id = b.bus_id
                WHERE t.trip_id = %s
                FOR UPDATE
            """
            cursor.execute(lock_sql, (trip_id,))
            trip_row = cursor.fetchone()

            if not trip_row:
                raise ValueError(f"Selected trip #{trip_id} does not exist.")

            # 2. Check if trip is cancelled
            if trip_row["trip_status"] == "CANCELLED":
                raise ValueError("Cannot book ticket: The scheduled service run has been CANCELLED.")

            # 3. Check passenger exists
            cursor.execute("SELECT passenger_name FROM Passenger WHERE passenger_id = %s", (passenger_id,))
            p_row = cursor.fetchone()
            if not p_row:
                raise ValueError(f"Passenger #{passenger_id} not found.")

            # 4. Count currently booked seats under lock
            count_sql = """
                SELECT COUNT(*) AS booked_seats
                FROM Ticket
                WHERE trip_id = %s
                  AND travel_status IN ('BOOKED', 'USED')
            """
            cursor.execute(count_sql, (trip_id,))
            booked_count = cursor.fetchone()["booked_seats"]
            bus_cap = trip_row["bus_capacity"]

            # 5. Overbooking prevention
            if booked_count >= bus_cap:
                raise ValueError(f"Booking Rejected: Bus is at maximum capacity ({booked_count}/{bus_cap} seats booked).")

            # 6. Generate unique ticket number
            date_str = trip_row["service_date"].strftime("%Y%m%d") if hasattr(trip_row["service_date"], "strftime") else str(trip_row["service_date"]).replace("-", "")
            unique_suffix = uuid.uuid4().hex[:6].upper()
            ticket_number = f"TKT-{date_str}-{trip_id:03d}-{unique_suffix}"

            fare = custom_fare if custom_fare is not None else float(trip_row["base_fare"])

            # 7. Insert the ticket
            insert_sql = """
                INSERT INTO Ticket (
                    ticket_number, trip_id, passenger_id, fare, booking_time, travel_status, payment_method
                ) VALUES (%s, %s, %s, %s, NOW(), 'BOOKED', %s)
            """
            cursor.execute(insert_sql, (ticket_number, trip_id, passenger_id, fare, payment_method))
            ticket_id = cursor.lastrowid

            # 8. Commit transaction
            conn.commit()

            return {
                "ticket_id": ticket_id,
                "ticket_number": ticket_number,
                "passenger_name": p_row["passenger_name"],
                "trip_id": trip_id,
                "fare": fare,
                "payment_method": payment_method,
                "remaining_seats": (bus_cap - booked_count - 1),
                "message": "Ticket successfully booked and transaction committed.",
            }

        except Exception as err:
            conn.rollback()
            raise err
        finally:
            cursor.close()


def cancel_ticket(ticket_id: int, reason: str = "Passenger request") -> int:
    """Cancels a booked ticket and marks status as CANCELLED or REFUNDED."""
    tkt = execute_query("SELECT travel_status, fare FROM Ticket WHERE ticket_id = %s", (ticket_id,))
    if not tkt:
        raise ValueError(f"Ticket #{ticket_id} does not exist.")

    curr_status = tkt[0]["travel_status"]
    if curr_status in ("CANCELLED", "REFUNDED"):
        raise ValueError(f"Ticket is already {curr_status}.")

    sql = "UPDATE Ticket SET travel_status = 'CANCELLED' WHERE ticket_id = %s"
    return execute_dml(sql, (ticket_id,))


def get_recent_tickets(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves recent ticketing transactions."""
    sql = """
        SELECT 
            tk.ticket_id,
            tk.ticket_number,
            tk.trip_id,
            t.service_date,
            r.route_code,
            r.route_name,
            p.passenger_name,
            p.passenger_code,
            tk.fare,
            tk.booking_time,
            tk.travel_status,
            tk.payment_method
        FROM Ticket tk
        INNER JOIN Trip t ON tk.trip_id = t.trip_id
        INNER JOIN Schedule sc ON t.schedule_id = sc.schedule_id
        INNER JOIN Route r ON sc.route_id = r.route_id
        INNER JOIN Passenger p ON tk.passenger_id = p.passenger_id
        ORDER BY tk.booking_time DESC
        LIMIT %s
    """
    return execute_query(sql, (limit,))
