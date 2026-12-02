"""
Timetables and Operational Trips Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from datetime import date, datetime, time
from config.database import get_connection_status
from services.bus_service import get_all_buses, get_eligible_drivers
from services.route_service import get_all_routes
from services.schedule_service import (
    create_schedule,
    get_all_schedules,
    update_schedule_status,
)
from services.trip_service import (
    create_trip,
    get_all_trips,
    get_trip_by_id,
    update_trip_status,
)

st.set_page_config(page_title="Schedules & Trips | Transit DBMS", page_icon="⏱️", layout="wide")
st.title("⏱️ Timetables & Operational Trips")
st.markdown("Configure recurring route schedules, instantiate daily service runs, and track real-time trip status.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_trips, tab_scheds, tab_create_trip, tab_create_sched = st.tabs(
    ["Daily Operational Trips", "Master Timetables (Schedules)", "Dispatch / Run Trip", "Create Timetable Schedule"]
)

# ----------------------------------------------------------------------------
# TAB 1: OPERATIONAL TRIPS
# ----------------------------------------------------------------------------
with tab_trips:
    st.subheader("Daily Operational Trips")
    f_c1, f_c2, f_c3 = st.columns(3)
    with f_c1:
        f_date = st.date_input("Filter by Service Date:", date(2026, 10, 20), key="f_trip_date")
    with f_c2:
        f_status = st.selectbox("Filter Status:", ["ALL", "SCHEDULED", "IN_PROGRESS", "COMPLETED", "DELAYED", "CANCELLED"], key="f_trip_stat")
    with f_c3:
        all_r = get_all_routes()
        r_opts = {"ALL": None}
        r_opts.update({f"{r['route_code']} - {r['route_name']}": r["route_id"] for r in all_r})
        f_route_label = st.selectbox("Filter Route:", list(r_opts.keys()), key="f_trip_route")

    trips = get_all_trips(
        service_date=str(f_date) if f_date else None,
        status=f_status if f_status != "ALL" else None,
        route_id=r_opts[f_route_label],
    )

    if trips:
        df_t = pd.DataFrame(trips)
        st.dataframe(
            df_t[["trip_id", "service_date", "departure_time", "arrival_time", "route_code", "registration_no", "driver_name", "status", "actual_start", "actual_end", "remarks"]],
            use_container_width=True,
            height=320,
        )

        st.markdown("---")
        st.subheader("Update Live Trip Status")
        u_c1, u_c2 = st.columns([1, 1.5])
        with u_c1:
            trip_choice = {f"Trip #{t['trip_id']} - {t['route_code']} ({t['departure_time']}) [{t['status']}]": t["trip_id"] for t in trips}
            selected_t_label = st.selectbox("Select Trip to Update:", list(trip_choice.keys()))
            target_trip_id = trip_choice[selected_t_label]
            target_trip = get_trip_by_id(target_trip_id)

        with u_c2:
            if target_trip:
                with st.form("form_update_trip"):
                    new_status = st.selectbox("Update Operational Status:", ["SCHEDULED", "IN_PROGRESS", "COMPLETED", "DELAYED", "CANCELLED"], index=["SCHEDULED", "IN_PROGRESS", "COMPLETED", "DELAYED", "CANCELLED"].index(target_trip["status"]))
                    act_start_in = st.text_input("Actual Start Timestamp (YYYY-MM-DD HH:MM:SS):", str(target_trip["actual_start"] or ""))
                    act_end_in = st.text_input("Actual End Timestamp (YYYY-MM-DD HH:MM:SS):", str(target_trip["actual_end"] or ""))
                    remarks_in = st.text_input("Remarks / Notes:", target_trip["remarks"] or "")
                    upd_btn = st.form_submit_button("Save Status Update")

                    if upd_btn:
                        try:
                            update_trip_status(target_trip_id, new_status, act_start_in or None, act_end_in or None, remarks_in)
                            st.success(f"Trip #{target_trip_id} updated successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to update trip: {e}")
    else:
        st.info("No operational trips match the selected filter criteria.")

# ----------------------------------------------------------------------------
# TAB 2: MASTER TIMETABLES (SCHEDULES)
# ----------------------------------------------------------------------------
with tab_scheds:
    st.subheader("Master Timetable Schedules")
    schedules = get_all_schedules()
    if schedules:
        df_s = pd.DataFrame(schedules)
        st.dataframe(
            df_s[["schedule_id", "route_code", "route_name", "departure_time", "arrival_time", "scheduled_duration", "bus_registration_no", "driver_name", "operating_days", "schedule_status"]],
            use_container_width=True,
            height=350,
        )
    else:
        st.info("No schedules configured.")

# ----------------------------------------------------------------------------
# TAB 3: DISPATCH / RUN TRIP FROM TIMETABLE
# ----------------------------------------------------------------------------
with tab_create_trip:
    st.subheader("Dispatch Scheduled Trip for a Date")
    st.markdown("Generates an active service instance from an existing timetable. Prevents duplicate runs.")
    if schedules:
        sched_options = {f"Schedule #{s['schedule_id']} - {s['route_code']} ({s['departure_time']} - {s['arrival_time']}) Bus: {s['bus_registration_no']} Driver: {s['driver_name']}": s["schedule_id"] for s in schedules}
        with st.form("form_dispatch_trip"):
            chosen_sched = st.selectbox("Select Master Schedule:", list(sched_options.keys()))
            chosen_date = st.date_input("Service Date:", date.today())
            dispatch_btn = st.form_submit_button("Instantiate Trip")

            if dispatch_btn:
                try:
                    create_trip(sched_options[chosen_sched], str(chosen_date))
                    st.success(f"Trip created successfully for {chosen_date}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Cannot dispatch trip: {e}")

# ----------------------------------------------------------------------------
# TAB 4: CREATE TIMETABLE SCHEDULE
# ----------------------------------------------------------------------------
with tab_create_sched:
    st.subheader("Configure New Timetable Schedule")
    all_buses = get_all_buses()
    eligible_drivers = get_eligible_drivers()

    if not all_r or not all_buses or not eligible_drivers:
        st.warning("Ensure active routes, registered buses, and valid active drivers exist.")
    else:
        r_map = {f"{r['route_code']} - {r['route_name']}": r["route_id"] for r in all_r}
        b_map = {f"{b['registration_no']} ({b['bus_model']}) [{b['status']}]": b["bus_id"] for b in all_buses}
        d_map = {f"{d['employee_code']} - {d['driver_name']} (Expires: {d['license_expiry']})": d["driver_id"] for d in eligible_drivers}

        with st.form("form_create_schedule"):
            sc_route = st.selectbox("Transit Route:", list(r_map.keys()))
            sc_bus = st.selectbox("Assigned Bus Vehicle:", list(b_map.keys()))
            sc_driver = st.selectbox("Assigned Driver (Valid License Only):", list(d_map.keys()))
            col_t1, col_t2 = st.columns(2)
            with col_t1:
                t_dep = st.time_input("Scheduled Departure Time:", time(8, 0))
            with col_t2:
                t_arr = st.time_input("Scheduled Arrival Time:", time(9, 15))

            sc_days = st.text_input("Operating Days:", "MON,TUE,WED,THU,FRI,SAT,SUN")
            sc_eff = st.date_input("Effective From Date:", date.today())
            submit_sc = st.form_submit_button("Save Schedule")

            if submit_sc:
                try:
                    create_schedule(
                        r_map[sc_route],
                        b_map[sc_bus],
                        d_map[sc_driver],
                        t_dep,
                        t_arr,
                        sc_days,
                        sc_eff,
                    )
                    st.success("New schedule created and stored in database!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Schedule creation rejected: {e}")
