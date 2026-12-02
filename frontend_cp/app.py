"""
Intelligent Public Transport Management System
Main Executive Dashboard (Streamlit Web Interface)
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config.database import get_connection_status
from services.analytics_service import (
    get_bus_status_distribution,
    get_dashboard_kpis,
    get_hourly_demand,
    get_monthly_revenue,
    get_most_delayed_stops,
    get_route_popularity,
    get_trip_status_distribution,
)
from services.maintenance_service import get_all_maintenance
from services.trip_service import get_all_trips, get_trip_delays
from utils.formatting import format_currency, format_status_badge

# Page Configuration
st.set_page_config(
    page_title="Intelligent Public Transport Management",
    page_icon="🚌",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Corporate Transit Styling
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 800;
        color: #0F172A;
        margin-bottom: 0px;
    }
    .sub-header {
        font-size: 1.05rem;
        font-weight: 400;
        color: #475569;
        margin-bottom: 25px;
    }
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        margin-bottom: 12px;
    }
    .kpi-label {
        font-size: 0.82rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .kpi-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #0F172A;
        margin-top: 4px;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #10B981;
        font-weight: 500;
        margin-top: 2px;
    }
    .section-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #1E293B;
        margin-top: 20px;
        margin-bottom: 15px;
        border-left: 4px solid #2563EB;
        padding-left: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Header Section
st.markdown('<div class="main-header">INTELLIGENT PUBLIC TRANSPORT MANAGEMENT SYSTEM</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Database-driven Transit Operations and Analytics &bull; College DBMS Course Project</div>', unsafe_allow_html=True)

# Verify Database Connection
db_connected, db_msg = get_connection_status()

if not db_connected:
    st.error(f"**Database Connection Status:** {db_msg}")
    st.info(
        """
        ### 🛠️ Database Setup Instructions:
        1. **Ensure MySQL Server is running** on your local machine (default port 3306).
        2. **Configure your credentials** in the `.env` file (copy from `.env.example`).
        3. **Initialize the database** by executing the scripts in the `database/` folder:
           - `01_create_database.sql`
           - `02_create_tables.sql`
           - `03_insert_sample_data.sql`
           - `04_create_views.sql`
           - `05_create_indexes.sql`
           - `06_create_procedures.sql`
           - `07_create_functions.sql`
           - `08_create_triggers.sql`
        4. Run `python check_setup.py` in the terminal to verify tables and connectivity.
        5. Refresh this browser page once the database is populated.
        """
    )
    st.stop()

# Load Dashboard KPIs
try:
    kpis = get_dashboard_kpis()
except Exception as e:
    st.error(f"Error querying database KPIs: {e}")
    st.stop()

# Render KPI Metric Cards
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">Active Fleet / Total</div>
            <div class="kpi-value">{kpis['available_buses']} <span style="font-size:1.1rem; color:#64748B;">/ {kpis['total_buses']}</span></div>
            <div class="kpi-sub">{round((kpis['available_buses']/max(1, kpis['total_buses']))*100)}% Available for Service</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">Operational Routes</div>
            <div class="kpi-value">{kpis['active_routes']}</div>
            <div class="kpi-sub">Active Transit Corridors</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">Completed Trips</div>
            <div class="kpi-value">{kpis['completed_trips']} <span style="font-size:1.1rem; color:#64748B;">/ {kpis['total_trips']}</span></div>
            <div class="kpi-sub">{round((kpis['completed_trips']/max(1, kpis['total_trips']))*100)}% Operational Execution</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">Earned Ticket Revenue</div>
            <div class="kpi-value">{format_currency(kpis['total_revenue'])}</div>
            <div class="kpi-sub">{kpis['passenger_journeys']} Confirmed Journeys</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown('<div class="section-title">Network Analytics & Revenue Overview</div>', unsafe_allow_html=True)

# Row 1 Charts: Revenue and Demand
col_rev, col_demand = st.columns([1, 1])

with col_rev:
    st.subheader("Monthly Commercial Revenue")
    df_rev = get_monthly_revenue()
    if not df_rev.empty:
        fig_rev = px.bar(
            df_rev,
            x="month",
            y=["earned_revenue", "refunded_fare"],
            barmode="group",
            labels={"value": "Amount (INR)", "month": "Month", "variable": "Revenue Stream"},
            color_discrete_map={"earned_revenue": "#2563EB", "refunded_fare": "#EF4444"},
        )
        fig_rev.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20), legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_rev, use_container_width=True)
    else:
        st.info("No revenue records available yet.")

with col_demand:
    st.subheader("Passenger Demand by Departure Hour")
    df_demand = get_hourly_demand()
    if not df_demand.empty:
        fig_demand = px.bar(
            df_demand,
            x="hour",
            y="passenger_count",
            labels={"hour": "Hour of Day (24h)", "passenger_count": "Passengers Booked"},
            color="passenger_count",
            color_continuous_scale="Tealgrn",
        )
        fig_demand.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20), coloraxis_showscale=False)
        st.plotly_chart(fig_demand, use_container_width=True)
    else:
        st.info("No demand records available yet.")

# Row 2 Charts: Popularity & Status Breakdown
col_pop, col_status = st.columns([1.2, 0.8])

with col_pop:
    st.subheader("Top Transit Corridors by Passenger Volume")
    df_pop = get_route_popularity().head(8)
    if not df_pop.empty:
        fig_pop = px.bar(
            df_pop,
            x="passenger_count",
            y="route_code",
            orientation="h",
            labels={"passenger_count": "Passengers Booked", "route_code": "Route"},
            color="passenger_count",
            color_continuous_scale="Blues",
            text="passenger_count",
        )
        fig_pop.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20), yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
        st.plotly_chart(fig_pop, use_container_width=True)
    else:
        st.info("No route data found.")

with col_status:
    st.subheader("Trip Operational Status")
    df_trip_status = get_trip_status_distribution()
    if not df_trip_status.empty:
        fig_status = px.pie(
            df_trip_status,
            values="trip_count",
            names="status",
            hole=0.45,
            color="status",
            color_discrete_map={
                "COMPLETED": "#10B981",
                "SCHEDULED": "#3B82F6",
                "IN_PROGRESS": "#06B6D4",
                "DELAYED": "#F97316",
                "CANCELLED": "#EF4444",
            },
        )
        fig_status.update_layout(height=300, margin=dict(l=20, r=20, t=20, b=20), legend=dict(orientation="h", y=-0.1))
        st.plotly_chart(fig_status, use_container_width=True)
    else:
        st.info("No trip records found.")

# Recent Operational Activity
st.markdown('<div class="section-title">Live Operational Logs & Maintenance Alerts</div>', unsafe_allow_html=True)
t1, t2, t3 = st.tabs(["Recent Trips", "Recent Delays", "Active Maintenance Alerts"])

with t1:
    trips = get_all_trips()[:10]
    if trips:
        df_trips = pd.DataFrame(trips)[
            ["trip_id", "service_date", "route_code", "registration_no", "driver_name", "status", "actual_start", "actual_end"]
        ]
        st.dataframe(df_trips, use_container_width=True)
    else:
        st.write("No trips found.")

with t2:
    delays = get_trip_delays()[:10]
    if delays:
        df_delays = pd.DataFrame(delays)[
            ["delay_id", "service_date", "route_code", "stop_name", "delay_minutes", "reason", "severity"]
        ]
        st.dataframe(df_delays, use_container_width=True)
    else:
        st.write("No delays recorded.")

with t3:
    maint = get_all_maintenance(status="IN_PROGRESS") + get_all_maintenance(status="SCHEDULED")
    if maint:
        df_maint = pd.DataFrame(maint)[
            ["maintenance_id", "registration_no", "service_date", "maintenance_type", "description", "cost", "downtime_hours", "maintenance_status"]
        ]
        st.dataframe(df_maint, use_container_width=True)
    else:
        st.success("All fleet vehicles are operational. No pending maintenance alerts.")
