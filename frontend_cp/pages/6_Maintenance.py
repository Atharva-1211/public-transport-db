"""
Fleet Maintenance and Workshop Operations Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from datetime import date
from config.database import get_connection_status
from services.bus_service import get_all_buses
from services.maintenance_service import (
    complete_maintenance,
    get_all_maintenance,
    get_maintenance_cost_by_bus,
    schedule_maintenance,
)
from utils.formatting import format_currency

st.set_page_config(page_title="Maintenance | Transit DBMS", page_icon="🔧", layout="wide")
st.title("🔧 Fleet Maintenance & Workshop Operations")
st.markdown("Schedule periodic servicing, log repairs, track downtime hours, and safeguard vehicle availability transitions.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_active, tab_schedule, tab_costs = st.tabs(
    ["Active Maintenance & Completion", "Schedule New Maintenance", "Fleet Maintenance Expenditure"]
)

# ----------------------------------------------------------------------------
# TAB 1: ACTIVE MAINTENANCE & COMPLETION
# ----------------------------------------------------------------------------
with tab_active:
    st.subheader("Buses Currently in Workshop / Pending Servicing")
    active_maint = get_all_maintenance(status="IN_PROGRESS") + get_all_maintenance(status="SCHEDULED")

    if active_maint:
        df_act = pd.DataFrame(active_maint)
        st.dataframe(
            df_act[["maintenance_id", "registration_no", "bus_model", "current_bus_status", "service_date", "maintenance_type", "description", "cost", "downtime_hours", "maintenance_status"]],
            use_container_width=True,
        )

        st.markdown("---")
        st.subheader("Complete Maintenance & Safely Audit Bus Availability")
        st.info("💡 **Integrity Rule:** The system will verify if any other incomplete maintenance records exist for this bus before returning its status to 'AVAILABLE'.")

        c_comp1, c_comp2 = st.columns([1, 1.2])
        with c_comp1:
            m_options = {
                f"Job #{m['maintenance_id']} - {m['registration_no']} ({m['maintenance_type']}) [{m['maintenance_status']}]": m
                for m in active_maint
            }
            chosen_m_label = st.selectbox("Select Active Maintenance Job to Complete:", list(m_options.keys()))
            target_job = m_options[chosen_m_label]

        with c_comp2:
            with st.form("form_complete_maint"):
                actual_cost = st.number_input("Actual Invoiced Cost (₹):", min_value=0.0, value=float(target_job["cost"]), step=500.0)
                actual_downtime = st.number_input("Actual Downtime (hours):", min_value=0.0, value=float(target_job["downtime_hours"]), step=1.0)
                comp_date = st.date_input("Completion Date:", date.today())
                complete_btn = st.form_submit_button("Sign Off & Complete Maintenance", type="primary")

                if complete_btn:
                    try:
                        res = complete_maintenance(
                            target_job["maintenance_id"],
                            str(comp_date),
                            actual_cost,
                            actual_downtime,
                        )
                        st.success(res["message"])
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to complete maintenance: {e}")
    else:
        st.success("No active or scheduled maintenance work orders. Entire fleet is operational!")

    st.markdown("---")
    st.subheader("Historical Completed Work Orders")
    completed_maint = get_all_maintenance(status="COMPLETED")
    if completed_maint:
        st.dataframe(pd.DataFrame(completed_maint), use_container_width=True, height=280)

# ----------------------------------------------------------------------------
# TAB 2: SCHEDULE NEW MAINTENANCE
# ----------------------------------------------------------------------------
with tab_schedule:
    st.subheader("Log / Schedule Vehicle Maintenance")
    buses = get_all_buses()

    if buses:
        bus_choices = {f"{b['registration_no']} ({b['bus_model']}) - Depot: {b['depot_name']} [{b['status']}]": b["bus_id"] for b in buses}
        with st.form("form_schedule_maintenance"):
            sel_bus = st.selectbox("Select Fleet Vehicle:", list(bus_choices.keys()))
            m_type = st.selectbox("Maintenance Classification:", ["ROUTINE", "REPAIR", "INSPECTION", "EMERGENCY"])
            s_date = st.date_input("Scheduled Service Date:", date.today())
            desc = st.text_area("Detailed Scope of Work:", "Periodic 15,000 km engine oil, transmission fluid, and brake overhaul.")
            col_m1, col_m2 = st.columns(2)
            with col_m1:
                est_cost = st.number_input("Estimated Cost (₹):", min_value=0.0, value=4500.0, step=500.0)
            with col_m2:
                est_downtime = st.number_input("Estimated Downtime (hours):", min_value=0.0, value=4.0, step=1.0)

            init_status = st.selectbox("Initial Status:", ["IN_PROGRESS", "SCHEDULED"])
            sub_maint = st.form_submit_button("Register Maintenance Order")

            if sub_maint:
                try:
                    m_id = schedule_maintenance(
                        bus_id=bus_choices[sel_bus],
                        service_date=str(s_date),
                        maintenance_type=m_type,
                        description=desc,
                        cost=est_cost,
                        downtime_hours=est_downtime,
                        status=init_status,
                    )
                    st.success(f"Maintenance Job #{m_id} registered. Bus marked as MAINTENANCE.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Registration failed: {e}")

# ----------------------------------------------------------------------------
# TAB 3: FLEET EXPENDITURE
# ----------------------------------------------------------------------------
with tab_costs:
    st.subheader("Cumulative Maintenance Cost & Downtime by Vehicle")
    cost_summary = get_maintenance_cost_by_bus()
    if cost_summary:
        st.dataframe(pd.DataFrame(cost_summary), use_container_width=True)
    else:
        st.info("No expenditure data recorded.")
