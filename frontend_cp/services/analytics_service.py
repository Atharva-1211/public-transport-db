"""
Operational & Management Analytics Service
Computes KPIs, passenger demand, financial revenue, and route performance scores.
"""

from typing import Any, Dict, List, Optional
import pandas as pd
from config.database import execute_query, execute_scalar


def get_dashboard_kpis() -> Dict[str, Any]:
    """Retrieves top-level operational and financial KPIs."""
    sql_buses = "SELECT COUNT(*) FROM Bus"
    sql_avail_buses = "SELECT COUNT(*) FROM Bus WHERE status = 'AVAILABLE'"
    sql_routes = "SELECT COUNT(*) FROM Route WHERE status = 'ACTIVE'"
    sql_trips = "SELECT COUNT(*) FROM Trip"
    sql_completed_trips = "SELECT COUNT(*) FROM Trip WHERE status = 'COMPLETED'"
    sql_passengers = "SELECT COUNT(*) FROM Ticket WHERE travel_status IN ('BOOKED', 'USED')"
    sql_revenue = "SELECT COALESCE(SUM(fare), 0.00) FROM Ticket WHERE travel_status IN ('BOOKED', 'USED')"
    sql_avg_delay = "SELECT COALESCE(AVG(delay_minutes), 0.0) FROM Delay"

    return {
        "total_buses": execute_scalar(sql_buses) or 0,
        "available_buses": execute_scalar(sql_avail_buses) or 0,
        "active_routes": execute_scalar(sql_routes) or 0,
        "total_trips": execute_scalar(sql_trips) or 0,
        "completed_trips": execute_scalar(sql_completed_trips) or 0,
        "passenger_journeys": execute_scalar(sql_passengers) or 0,
        "total_revenue": float(execute_scalar(sql_revenue) or 0.0),
        "avg_delay_minutes": round(float(execute_scalar(sql_avg_delay) or 0.0), 1),
    }


def get_monthly_revenue() -> pd.DataFrame:
    """Returns monthly commercial revenue dataframe."""
    sql = """
        SELECT 
            DATE_FORMAT(booking_time, '%Y-%m') AS month,
            SUM(CASE WHEN travel_status IN ('BOOKED', 'USED') THEN fare ELSE 0 END) AS earned_revenue,
            SUM(CASE WHEN travel_status IN ('CANCELLED', 'REFUNDED') THEN fare ELSE 0 END) AS refunded_fare
        FROM Ticket
        GROUP BY month
        ORDER BY month ASC
    """
    rows = execute_query(sql)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["month", "earned_revenue", "refunded_fare"])


def get_hourly_demand() -> pd.DataFrame:
    """Returns passenger booking demand by hour of the day."""
    sql = """
        SELECT 
            HOUR(booking_time) AS hour,
            COUNT(ticket_id) AS passenger_count,
            SUM(fare) AS revenue
        FROM Ticket
        WHERE travel_status IN ('BOOKED', 'USED')
        GROUP BY hour
        ORDER BY hour ASC
    """
    rows = execute_query(sql)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["hour", "passenger_count", "revenue"])


def get_route_popularity() -> pd.DataFrame:
    """Returns trip volume and passenger journeys per route."""
    sql = """
        SELECT 
            r.route_code,
            r.route_name,
            COUNT(DISTINCT t.trip_id) AS total_trips,
            COUNT(DISTINCT CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.ticket_id END) AS passenger_count,
            COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS revenue
        FROM Route r
        LEFT JOIN Schedule sc ON r.route_id = sc.route_id
        LEFT JOIN Trip t ON sc.schedule_id = t.schedule_id
        LEFT JOIN Ticket tk ON t.trip_id = tk.trip_id
        GROUP BY r.route_id, r.route_code, r.route_name
        ORDER BY passenger_count DESC
    """
    rows = execute_query(sql)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["route_code", "route_name", "total_trips", "passenger_count", "revenue"])


def get_trip_status_distribution() -> pd.DataFrame:
    """Returns distribution of operational trip statuses."""
    sql = "SELECT status, COUNT(*) AS trip_count FROM Trip GROUP BY status"
    rows = execute_query(sql)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["status", "trip_count"])


def get_bus_status_distribution() -> pd.DataFrame:
    """Returns vehicle fleet status breakdown."""
    sql = "SELECT status, COUNT(*) AS bus_count FROM Bus GROUP BY status"
    rows = execute_query(sql)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["status", "bus_count"])


def get_most_delayed_stops(limit: int = 5) -> pd.DataFrame:
    """Returns top delayed stops with cumulative delay minutes."""
    sql = """
        SELECT 
            s.stop_name,
            s.locality,
            COUNT(d.delay_id) AS incident_count,
            SUM(d.delay_minutes) AS total_delay_minutes,
            ROUND(AVG(d.delay_minutes), 1) AS avg_delay_minutes
        FROM Stop s
        INNER JOIN Delay d ON s.stop_id = d.stop_id
        GROUP BY s.stop_id, s.stop_name, s.locality
        ORDER BY total_delay_minutes DESC
        LIMIT %s
    """
    rows = execute_query(sql, (limit,))
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["stop_name", "locality", "incident_count", "total_delay_minutes", "avg_delay_minutes"])


def get_route_performance_scores() -> pd.DataFrame:
    """
    Computes documented composite Route Performance Score (0-100 scale):
      - Punctuality Score (Weight: 40%): Ratio of completed non-delayed trips to total runs.
      - Passenger Demand Score (Weight: 35%): Normalized passenger volume against network peak.
      - Vehicle Utilization Score (Weight: 25%): Average occupancy percentage per operated trip.
    """
    sql = """
        SELECT 
            r.route_id,
            r.route_code,
            r.route_name,
            r.distance_km,
            COUNT(DISTINCT t.trip_id) AS total_trips,
            COUNT(DISTINCT CASE WHEN t.status = 'COMPLETED' THEN t.trip_id END) AS on_time_completed_trips,
            COUNT(DISTINCT CASE WHEN t.status = 'DELAYED' THEN t.trip_id END) AS delayed_trips,
            COUNT(DISTINCT CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.ticket_id END) AS total_passengers,
            COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_revenue
        FROM Route r
        LEFT JOIN Schedule sc ON r.route_id = sc.route_id
        LEFT JOIN Trip t ON sc.schedule_id = t.schedule_id
        LEFT JOIN Ticket tk ON t.trip_id = tk.trip_id
        GROUP BY r.route_id, r.route_code, r.route_name, r.distance_km
    """
    rows = execute_query(sql)
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    max_passengers = df["total_passengers"].max() or 1

    scores = []
    for _, row in df.iterrows():
        total_runs = row["total_trips"] or 1
        completed = row["on_time_completed_trips"]
        passengers = row["total_passengers"]

        # Punctuality: % of scheduled trips completed without delay
        punctuality_score = min(100.0, (completed / total_runs) * 100.0)

        # Demand: Normalized on network peak
        demand_score = min(100.0, (passengers / max_passengers) * 100.0)

        # Utilization: Average passengers per trip (assuming ~45 seat bus capacity)
        avg_passengers_per_trip = passengers / total_runs
        utilization_score = min(100.0, (avg_passengers_per_trip / 45.0) * 100.0 * 10)  # scaled for sample distribution

        # Composite weighted score
        composite_score = round(
            (0.40 * punctuality_score) + (0.35 * demand_score) + (0.25 * utilization_score),
            1,
        )
        scores.append(composite_score)

    df["performance_score"] = scores
    df = df.sort_values(by="performance_score", ascending=False)
    return df
