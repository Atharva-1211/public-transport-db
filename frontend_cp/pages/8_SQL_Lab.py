"""
Educational SQL Laboratory Page
Intelligent Public Transport Management System (DBMS Course Project)
"""

import time
import streamlit as st
import pandas as pd
from config.database import execute_query, get_connection_status

st.set_page_config(page_title="SQL Lab | Transit DBMS", page_icon="🔬", layout="wide")
st.title("🔬 Educational SQL Laboratory")
st.markdown(
    "Interactive SQL learning environment demonstrating relational joins, subqueries, aggregates, and views on MySQL."
)

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

# Curated SQL Query Catalog
SQL_CATALOG = {
    "1. Fleet Overview (INNER JOIN Depot)": {
        "category": "Basic Queries & Joins",
        "sql": """SELECT b.bus_id, b.registration_no, b.bus_model, b.capacity, b.status, d.depot_name, d.location
FROM Bus b
INNER JOIN Depot d ON b.depot_id = d.depot_id
ORDER BY b.bus_id ASC;""",
        "explanation": "Demonstrates a basic INNER JOIN between Bus and Depot to display vehicle assignments.",
    },
    "2. Active Routes with Fares": {
        "category": "Basic Queries & Joins",
        "sql": """SELECT route_code, route_name, source, destination, distance_km, estimated_duration_minutes, base_fare
FROM Route
WHERE status = 'ACTIVE'
ORDER BY route_code ASC;""",
        "explanation": "Demonstrates table projection, filtering using WHERE status = 'ACTIVE', and column sorting.",
    },
    "3. Driver Compliance & License Expiry": {
        "category": "Basic Queries & Joins",
        "sql": """SELECT employee_code, driver_name, phone, license_number, license_expiry, DATEDIFF(license_expiry, CURDATE()) AS days_until_expiry, employment_status
FROM Driver
WHERE license_expiry <= DATE_ADD(CURDATE(), INTERVAL 365 DAY)
ORDER BY license_expiry ASC;""",
        "explanation": "Demonstrates temporal date arithmetic functions DATEDIFF and DATE_ADD for regulatory compliance.",
    },
    "4. Sequential Route Itinerary (RouteStop 3NF Junction)": {
        "category": "Relational Joins",
        "sql": """SELECT r.route_code, r.route_name, rs.stop_sequence, s.stop_code, s.stop_name, s.locality, rs.distance_from_start_km, rs.estimated_minutes_from_start
FROM Route r
INNER JOIN RouteStop rs ON r.route_id = rs.route_id
INNER JOIN Stop s ON rs.stop_id = s.stop_id
WHERE r.route_code = 'R-101'
ORDER BY rs.stop_sequence ASC;""",
        "explanation": "Demonstrates a multi-table INNER JOIN traversing the RouteStop junction table in 3NF.",
    },
    "5. Commuter Activity (LEFT OUTER JOIN)": {
        "category": "Relational Joins",
        "sql": """SELECT p.passenger_id, p.passenger_code, p.passenger_name, p.passenger_category, COUNT(tk.ticket_id) AS total_tickets_booked, COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_spent
FROM Passenger p
LEFT JOIN Ticket tk ON p.passenger_id = tk.passenger_id
GROUP BY p.passenger_id, p.passenger_code, p.passenger_name, p.passenger_category
ORDER BY total_tickets_booked ASC, p.passenger_id ASC
LIMIT 15;""",
        "explanation": "Demonstrates a LEFT OUTER JOIN to retain all passengers, including commuters who have never booked a ticket.",
    },
    "6. Master Timetable (4-Table JOIN)": {
        "category": "Relational Joins",
        "sql": """SELECT sc.schedule_id, r.route_code, b.registration_no, dr.driver_name, sc.departure_time, sc.arrival_time, sc.operating_days
FROM Schedule sc
JOIN Route r ON sc.route_id = r.route_id
JOIN Bus b ON sc.bus_id = b.bus_id
JOIN Driver dr ON sc.driver_id = dr.driver_id
WHERE sc.status = 'ACTIVE'
ORDER BY sc.departure_time ASC;""",
        "explanation": "Demonstrates combining four related tables (Schedule, Route, Bus, Driver) to produce an operational dispatch sheet.",
    },
    "7. Self Join on Depot Buses": {
        "category": "Relational Joins",
        "sql": """SELECT b1.depot_id, d.depot_name, b1.registration_no AS bus_a, b1.bus_model AS model_a, b2.registration_no AS bus_b, b2.bus_model AS model_b
FROM Bus b1
JOIN Bus b2 ON b1.depot_id = b2.depot_id AND b1.bus_id < b2.bus_id
JOIN Depot d ON b1.depot_id = d.depot_id
WHERE b1.depot_id = 1
ORDER BY b1.bus_id, b2.bus_id
LIMIT 8;""",
        "explanation": "Demonstrates a Self-Join on the Bus table to pair distinct buses stationed at the same facility.",
    },
    "8. Non-Equijoin Distance Categorization": {
        "category": "Relational Joins",
        "sql": """SELECT route_code, route_name, distance_km,
       CASE 
           WHEN distance_km < 10.00 THEN 'Short Haul (<10 km)'
           WHEN distance_km BETWEEN 10.00 AND 20.00 THEN 'Medium Haul (10-20 km)'
           ELSE 'Long Haul (>20 km)'
       END AS distance_tier, base_fare
FROM Route
ORDER BY distance_km DESC;""",
        "explanation": "Demonstrates a Non-Equijoin classification technique using range evaluation conditions.",
    },
    "9. Earned Revenue by Corridor (Aggregate with Filter)": {
        "category": "Aggregate Analytics",
        "sql": """SELECT r.route_code, r.route_name, COUNT(tk.ticket_id) AS valid_tickets, COALESCE(SUM(tk.fare), 0.00) AS total_earned_revenue
FROM Route r
INNER JOIN Schedule sc ON r.route_id = sc.route_id
INNER JOIN Trip t ON sc.schedule_id = t.schedule_id
INNER JOIN Ticket tk ON t.trip_id = tk.trip_id
WHERE tk.travel_status IN ('BOOKED', 'USED')
GROUP BY r.route_id, r.route_code, r.route_name
ORDER BY total_earned_revenue DESC;""",
        "explanation": "Demonstrates SUM and COUNT aggregates with strict exclusion of CANCELLED and REFUNDED fares.",
    },
    "10. Hourly Passenger Demand (Rush Hour Curve)": {
        "category": "Aggregate Analytics",
        "sql": """SELECT HOUR(booking_time) AS hour_of_day, COUNT(ticket_id) AS passenger_count, ROUND(SUM(fare), 2) AS hourly_revenue
FROM Ticket
WHERE travel_status IN ('BOOKED', 'USED')
GROUP BY hour_of_day
ORDER BY hour_of_day ASC;""",
        "explanation": "Demonstrates date extraction function HOUR() with GROUP BY to identify peak morning and evening commuter windows.",
    },
    "11. Top 5 Most Delayed Stops (Bottleneck Hotspots)": {
        "category": "Aggregate Analytics",
        "sql": """SELECT s.stop_code, s.stop_name, s.locality, COUNT(d.delay_id) AS delay_events, SUM(d.delay_minutes) AS total_delay_mins, ROUND(AVG(d.delay_minutes), 1) AS avg_delay_mins
FROM Stop s
INNER JOIN Delay d ON s.stop_id = d.stop_id
GROUP BY s.stop_id, s.stop_code, s.stop_name, s.locality
ORDER BY total_delay_mins DESC
LIMIT 5;""",
        "explanation": "Demonstrates aggregation across Delay records joined to Stop infrastructure to find congestion choke-points.",
    },
    "12. Driver Workload & Completion Rate": {
        "category": "Aggregate Analytics",
        "sql": """SELECT dr.employee_code, dr.driver_name, COUNT(t.trip_id) AS total_assigned_trips, SUM(CASE WHEN t.status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_trips, SUM(CASE WHEN t.status = 'DELAYED' THEN 1 ELSE 0 END) AS delayed_trips, ROUND((SUM(CASE WHEN t.status = 'COMPLETED' THEN 1 ELSE 0 END) / NULLIF(COUNT(t.trip_id), 0)) * 100, 1) AS completion_rate_pct
FROM Driver dr
LEFT JOIN Schedule sc ON dr.driver_id = sc.driver_id
LEFT JOIN Trip t ON sc.schedule_id = t.schedule_id
GROUP BY dr.driver_id, dr.employee_code, dr.driver_name
ORDER BY completed_trips DESC;""",
        "explanation": "Demonstrates conditional aggregation using CASE expressions inside SUM() to calculate percentage completion rates.",
    },
    "13. Single-Row Subquery (=)": {
        "category": "Subqueries",
        "sql": """SELECT route_id, route_code, route_name, distance_km
FROM Route
WHERE distance_km = (SELECT MAX(distance_km) FROM Route);""",
        "explanation": "Demonstrates a single-row scalar subquery evaluating the maximum distance and returning the corresponding record.",
    },
    "14. Multi-Row Subquery (IN)": {
        "category": "Subqueries",
        "sql": """SELECT bus_id, registration_no, bus_model, capacity, status
FROM Bus
WHERE bus_id IN (
    SELECT DISTINCT bus_id 
    FROM Schedule 
    WHERE route_id IN (
        SELECT route_id FROM Route WHERE route_code IN ('R-101', 'R-102')
    )
);""",
        "explanation": "Demonstrates nested multi-row subqueries utilizing the IN predicate to traverse relational dependencies.",
    },
    "15. Subquery with EXISTS": {
        "category": "Subqueries",
        "sql": """SELECT r.route_id, r.route_code, r.route_name
FROM Route r
WHERE EXISTS (
    SELECT 1 
    FROM Schedule sc
    JOIN Trip t ON sc.schedule_id = t.schedule_id
    JOIN ServiceIncident inc ON t.trip_id = inc.trip_id
    WHERE sc.route_id = r.route_id
);""",
        "explanation": "Demonstrates the EXISTS operator for semi-joins, checking for presence of matching records without full joins.",
    },
    "16. Subquery with NOT EXISTS": {
        "category": "Subqueries",
        "sql": """SELECT b.bus_id, b.registration_no, b.bus_model, b.status
FROM Bus b
WHERE NOT EXISTS (
    SELECT 1 
    FROM Maintenance m 
    WHERE m.bus_id = b.bus_id 
      AND m.maintenance_type = 'EMERGENCY'
);""",
        "explanation": "Demonstrates the NOT EXISTS operator to find fleet vehicles that have never suffered an emergency breakdown.",
    },
    "17. Correlated Subquery": {
        "category": "Subqueries",
        "sql": """SELECT tk.ticket_id, tk.ticket_number, tk.trip_id, tk.fare
FROM Ticket tk
WHERE tk.fare >= (
    SELECT AVG(sub_tk.fare)
    FROM Ticket sub_tk
    WHERE sub_tk.trip_id = tk.trip_id
)
LIMIT 10;""",
        "explanation": "Demonstrates a Correlated Subquery where the inner query evaluates against the current row of the outer query.",
    },
    "18. Derived Table in FROM Clause": {
        "category": "Subqueries",
        "sql": """SELECT cat_summary.passenger_category, COUNT(cat_summary.passenger_id) AS total_passengers, ROUND(AVG(cat_summary.ticket_count), 1) AS avg_tickets_per_passenger, SUM(cat_summary.total_spent) AS category_revenue
FROM (
    SELECT p.passenger_id, p.passenger_category, COUNT(tk.ticket_id) AS ticket_count, COALESCE(SUM(CASE WHEN tk.travel_status IN ('BOOKED', 'USED') THEN tk.fare ELSE 0 END), 0.00) AS total_spent
    FROM Passenger p
    LEFT JOIN Ticket tk ON p.passenger_id = tk.passenger_id
    GROUP BY p.passenger_id, p.passenger_category
) AS cat_summary
GROUP BY cat_summary.passenger_category;""",
        "explanation": "Demonstrates using an inline derived table (sub-select in FROM) to compute two-level multi-stage aggregations.",
    },
}

col_sel, col_exec = st.columns([1, 2])

with col_sel:
    st.subheader("Select Curated Query")
    categories = list(set(q["category"] for q in SQL_CATALOG.values()))
    chosen_cat = st.selectbox("Filter Category:", ["ALL"] + sorted(categories))

    filtered_queries = {
        k: v for k, v in SQL_CATALOG.items()
        if chosen_cat == "ALL" or v["category"] == chosen_cat
    }

    selected_query_title = st.selectbox("Select SQL Query:", list(filtered_queries.keys()))
    query_obj = filtered_queries[selected_query_title]

    st.markdown(
        f"""
        <div style="background:#F1F5F9; border-left:4px solid #2563EB; padding:12px; border-radius:4px; margin-top:10px;">
            <b>DBMS Concept Demonstrated:</b><br>{query_obj['explanation']}
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_exec:
    st.subheader("SQL Code & Safe Execution")
    custom_sql = st.text_area("SQL Code Editor (Read-Only Enforcement):", query_obj["sql"], height=160)

    # Security check: Read-only SELECT enforcement
    sql_stripped = custom_sql.strip().upper()
    is_safe = (
        sql_stripped.startswith("SELECT")
        or sql_stripped.startswith("EXPLAIN")
        or sql_stripped.startswith("SHOW")
    )
    # Check for forbidden keywords that alter state
    forbidden = ["DROP", "ALTER", "TRUNCATE", "DELETE", "INSERT", "UPDATE", ";"]
    has_forbidden = any(f in sql_stripped for f in forbidden if not (f == ";" and sql_stripped.count(";") <= 1))

    c_btn, c_time = st.columns([1, 2])
    with c_btn:
        run_query = st.button("▶ Execute Query", type="primary")

    if run_query:
        if not is_safe:
            st.error("🚨 Security Sandbox: Only read-only SELECT queries are permitted in the educational lab.")
        else:
            try:
                start_t = time.time()
                clean_sql = custom_sql.rstrip(";")
                results = execute_query(clean_sql)
                elapsed_ms = round((time.time() - start_t) * 1000, 2)

                st.success(f"Query returned {len(results)} rows in {elapsed_ms} ms.")

                if results:
                    df_res = pd.DataFrame(results)
                    st.dataframe(df_res, use_container_width=True, height=350)
                    csv_data = df_res.to_csv(index=False).encode("utf-8")
                    st.download_button("📥 Download Results as CSV", csv_data, "query_results.csv", "text/csv")
                else:
                    st.info("Query executed successfully. Result set is empty (0 rows).")

            except Exception as e:
                st.error(f"MySQL Execution Error: {e}")
