"""
Operational and Management Analytics Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from config.database import get_connection_status
from services.analytics_service import (
    get_hourly_demand,
    get_monthly_revenue,
    get_most_delayed_stops,
    get_route_performance_scores,
    get_route_popularity,
)
from services.bus_service import get_all_buses
from services.maintenance_service import get_maintenance_cost_by_bus
from services.route_service import get_all_routes

st.set_page_config(page_title="Analytics | Transit DBMS", page_icon="📈", layout="wide")
st.title("📈 Operational & Management Analytics")
st.markdown("Multi-dimensional transit intelligence, demand curves, revenue attribution, and composite performance scoring.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_scores, tab_revenue, tab_demand, tab_delays, tab_fleet = st.tabs(
    ["Route Performance Scoring", "Revenue Analytics", "Passenger Demand", "Delays & Punctuality", "Fleet & Assets"]
)

# ----------------------------------------------------------------------------
# TAB 1: ROUTE PERFORMANCE SCORING
# ----------------------------------------------------------------------------
with tab_scores:
    st.subheader("Route Composite Performance Index (0-100 Scale)")
    st.markdown(
        """
        **Documented Methodology:**
        The Route Performance Score is a weighted evaluation metric combining:
        1. **Punctuality Score (40% Weight):** Ratio of completed, non-delayed trips to total scheduled runs.
        2. **Passenger Demand Score (35% Weight):** Passenger volume normalized against peak network volume.
        3. **Vehicle Utilization Score (25% Weight):** Average seat occupancy rate based on standard 45-seat capacity.
        $$\\text{Score} = (0.40 \\times \\text{Punctuality}) + (0.35 \\times \\text{Demand}) + (0.25 \\times \\text{Utilization})$$
        """
    )

    df_scores = get_route_performance_scores()
    if not df_scores.empty:
        c1, c2 = st.columns([1.4, 1])
        with c1:
            st.dataframe(
                df_scores[["route_code", "route_name", "performance_score", "total_trips", "on_time_completed_trips", "delayed_trips", "total_passengers", "total_revenue"]],
                use_container_width=True,
                height=350,
            )
        with c2:
            fig_score = px.bar(
                df_scores.head(8),
                x="performance_score",
                y="route_code",
                orientation="h",
                labels={"performance_score": "Composite Score (0-100)", "route_code": "Route"},
                color="performance_score",
                color_continuous_scale="Viridis",
                text="performance_score",
            )
            fig_score.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20), yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig_score, use_container_width=True)
    else:
        st.info("Insufficient trip and ticketing data to compute performance scores.")

# ----------------------------------------------------------------------------
# TAB 2: REVENUE ANALYTICS
# ----------------------------------------------------------------------------
with tab_revenue:
    st.subheader("Revenue by Transit Corridor & Time Period")
    c_r1, c_r2 = st.columns(2)

    with c_r1:
        st.markdown("**Earned Commercial Revenue by Route**")
        df_r_pop = get_route_popularity()
        if not df_r_pop.empty:
            fig_r_rev = px.bar(
                df_r_pop,
                x="route_code",
                y="revenue",
                labels={"revenue": "Earned Revenue (₹)", "route_code": "Route"},
                color="revenue",
                color_continuous_scale="Blues",
            )
            fig_r_rev.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_r_rev, use_container_width=True)

    with c_r2:
        st.markdown("**Monthly Revenue vs Refunded Amounts**")
        df_m_rev = get_monthly_revenue()
        if not df_m_rev.empty:
            fig_m_rev = px.line(
                df_m_rev,
                x="month",
                y="earned_revenue",
                markers=True,
                labels={"earned_revenue": "Net Revenue (₹)", "month": "Month"},
            )
            fig_m_rev.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_m_rev, use_container_width=True)

# ----------------------------------------------------------------------------
# TAB 3: PASSENGER DEMAND
# ----------------------------------------------------------------------------
with tab_demand:
    st.subheader("Passenger Demand Patterns & Peak Hours")
    df_h_dem = get_hourly_demand()
    if not df_h_dem.empty:
        fig_h = px.area(
            df_h_dem,
            x="hour",
            y="passenger_count",
            labels={"hour": "Hour of Day (24h)", "passenger_count": "Commuters Booked"},
            color_discrete_sequence=["#0284C7"],
        )
        fig_h.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_h, use_container_width=True)

        st.markdown(
            """
            > **Peak Travel Windows:**
            > - **Morning Commuter Peak:** 07:00 - 10:00 (Office & College trips)
            > - **Evening Return Rush:** 17:00 - 20:30 (Homebound transit)
            """
        )

# ----------------------------------------------------------------------------
# TAB 4: DELAYS & PUNCTUALITY
# ----------------------------------------------------------------------------
with tab_delays:
    st.subheader("Transit Bottleneck Analysis & Stop Delays")
    df_del = get_most_delayed_stops(limit=10)
    if not df_del.empty:
        fig_del = px.bar(
            df_del,
            x="total_delay_minutes",
            y="stop_name",
            orientation="h",
            labels={"total_delay_minutes": "Total Delay Minutes", "stop_name": "Bus Stop"},
            color="total_delay_minutes",
            color_continuous_scale="OrRd",
            text="total_delay_minutes",
        )
        fig_del.update_layout(height=350, margin=dict(l=20, r=20, t=20, b=20), yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_del, use_container_width=True)

# ----------------------------------------------------------------------------
# TAB 5: FLEET & ASSETS
# ----------------------------------------------------------------------------
with tab_fleet:
    st.subheader("Maintenance Costs & Asset Lifecycle Spend")
    df_m_cost = pd.DataFrame(get_maintenance_cost_by_bus())
    if not df_m_cost.empty:
        fig_mc = px.bar(
            df_m_cost,
            x="registration_no",
            y="total_cost",
            labels={"total_cost": "Total Spend (₹)", "registration_no": "Bus Registration"},
            color="total_cost",
            color_continuous_scale="Sunset",
            text="total_cost",
        )
        fig_mc.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_mc, use_container_width=True)
