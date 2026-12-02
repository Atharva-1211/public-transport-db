"""
Fleet Maintenance Service Module
Tracks vehicle servicing, maintenance costs, downtime, and safe availability updates.
"""

from datetime import date
from typing import Any, Dict, List, Optional
from config.database import call_procedure, execute_dml, execute_query, execute_scalar
from utils.validators import validate_non_negative_number


def get_all_maintenance(status: Optional[str] = None, bus_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Retrieves maintenance records with vehicle details."""
    sql = """
        SELECT 
            m.maintenance_id,
            m.bus_id,
            b.registration_no,
            b.bus_model,
            b.status AS current_bus_status,
            m.service_date,
            m.maintenance_type,
            m.description,
            m.cost,
            m.downtime_hours,
            m.status AS maintenance_status,
            m.completion_date
        FROM Maintenance m
        INNER JOIN Bus b ON m.bus_id = b.bus_id
        WHERE 1=1
    """
    params = []
    if status:
        sql += " AND m.status = %s"
        params.append(status)
    if bus_id:
        sql += " AND m.bus_id = %s"
        params.append(bus_id)

    sql += " ORDER BY m.service_date DESC, m.maintenance_id DESC"
    return execute_query(sql, tuple(params) if params else None)


def schedule_maintenance(
    bus_id: int,
    service_date: str,
    maintenance_type: str,
    description: str,
    cost: float = 0.0,
    downtime_hours: float = 0.0,
    status: str = "SCHEDULED",
) -> int:
    """Schedules or starts a maintenance job and updates bus status."""
    ok, err = validate_non_negative_number(cost, "Maintenance Cost")
    if not ok:
        raise ValueError(err)

    ok, err = validate_non_negative_number(downtime_hours, "Downtime Hours")
    if not ok:
        raise ValueError(err)

    # Insert maintenance
    sql = """
        INSERT INTO Maintenance (bus_id, service_date, maintenance_type, description, cost, downtime_hours, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    maint_id = execute_dml(sql, (bus_id, service_date, maintenance_type, description.strip(), cost, downtime_hours, status))

    # If active or in progress, set bus status to MAINTENANCE
    if status in ("SCHEDULED", "IN_PROGRESS"):
        execute_dml(
            "UPDATE Bus SET status = 'MAINTENANCE' WHERE bus_id = %s AND status != 'INACTIVE'",
            (bus_id,),
        )

    return maint_id


def complete_maintenance(
    maintenance_id: int,
    completion_date: Optional[str] = None,
    actual_cost: Optional[float] = None,
    actual_downtime: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Completes maintenance and safely evaluates whether the bus can be returned to AVAILABLE.
    Ensures bus is NOT marked AVAILABLE if other pending/in-progress maintenance jobs exist.
    """
    m_info = execute_query(
        "SELECT bus_id, cost, downtime_hours FROM Maintenance WHERE maintenance_id = %s",
        (maintenance_id,),
    )
    if not m_info:
        raise ValueError(f"Maintenance record #{maintenance_id} not found.")

    bus_id = m_info[0]["bus_id"]
    cost = actual_cost if actual_cost is not None else float(m_info[0]["cost"])
    downtime = actual_downtime if actual_downtime is not None else float(m_info[0]["downtime_hours"])
    comp_date = completion_date or str(date.today())

    # 1. Update maintenance status to COMPLETED
    sql_update = """
        UPDATE Maintenance
        SET status = 'COMPLETED',
            completion_date = %s,
            cost = %s,
            downtime_hours = %s
        WHERE maintenance_id = %s
    """
    execute_dml(sql_update, (comp_date, cost, downtime, maintenance_id))

    # 2. Check if this bus has other active maintenance records
    active_other_jobs = execute_scalar(
        """
        SELECT COUNT(*) 
        FROM Maintenance 
        WHERE bus_id = %s 
          AND maintenance_id != %s 
          AND status IN ('SCHEDULED', 'IN_PROGRESS')
        """,
        (bus_id, maintenance_id),
    )

    bus_status = execute_scalar("SELECT status FROM Bus WHERE bus_id = %s", (bus_id,))

    # 3. Only restore bus status to AVAILABLE if NO OTHER active jobs remain
    if (active_other_jobs == 0 or active_other_jobs is None) and bus_status == "MAINTENANCE":
        execute_dml("UPDATE Bus SET status = 'AVAILABLE' WHERE bus_id = %s", (bus_id,))
        new_status = "AVAILABLE"
    else:
        new_status = bus_status

    return {
        "maintenance_id": maintenance_id,
        "bus_id": bus_id,
        "remaining_active_jobs": active_other_jobs or 0,
        "updated_bus_status": new_status,
        "message": f"Maintenance completed. Bus status is now {new_status} ({active_other_jobs or 0} active jobs remaining).",
    }


def get_maintenance_cost_by_bus() -> List[Dict[str, Any]]:
    """Aggregates maintenance spend per vehicle."""
    sql = """
        SELECT 
            b.bus_id,
            b.registration_no,
            b.bus_model,
            COUNT(m.maintenance_id) AS total_events,
            COALESCE(SUM(m.cost), 0.00) AS total_cost,
            COALESCE(SUM(m.downtime_hours), 0.0) AS total_downtime_hours
        FROM Bus b
        LEFT JOIN Maintenance m ON b.bus_id = m.bus_id
        GROUP BY b.bus_id, b.registration_no, b.bus_model
        ORDER BY total_cost DESC
    """
    return execute_query(sql)
