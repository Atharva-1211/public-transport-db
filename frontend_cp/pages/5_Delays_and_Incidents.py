"""
Service Delays and Incidents Management Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from config.database import get_connection_status
from services.analytics_service import get_most_delayed_stops
from services.route_service import get_all_stops
from services.trip_service import (
    get_all_trips,
    get_service_incidents,
    get_trip_delays,
    record_delay,
    record_incident,
    update_incident_status,
)

st.set_page_config(page_title="Delays & Incidents | Transit DBMS", page_icon="⚠️", layout="wide")
st.title("⚠️ Delays & Service Disruptions")
st.markdown("Track corridor bottlenecks, record delay occurrences at stops, and resolve unexpected transit incidents.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_delays, tab_incidents, tab_hotspots = st.tabs(
    ["Delay Logs & Reporting", "Service Incidents & Resolution", "Delay Hotspot Analytics"]
)

# ----------------------------------------------------------------------------
# TAB 1: DELAY LOGS & REPORTING
# ----------------------------------------------------------------------------
with tab_delays:
    c_d1, c_d2 = st.columns([1.5, 1])

    with c_d1:
        st.subheader("Logged Operational Delays")
        delays = get_trip_delays()
        if delays:
            df_d = pd.DataFrame(delays)
            st.dataframe(
                df_d[["delay_id", "service_date", "route_code", "stop_name", "locality", "delay_minutes", "severity", "reason", "recorded_at"]],
                use_container_width=True,
                height=350,
            )
        else:
            st.info("No delay records found.")

    with c_d2:
        st.subheader("Record Delay Event")
        trips = get_all_trips()[:25]
        stops = get_all_stops()

        if trips and stops:
            trip_opts = {f"Trip #{t['trip_id']} - {t['service_date']} ({t['route_code']})": t["trip_id"] for t in trips}
            stop_opts = {f"{s['stop_code']} - {s['stop_name']}": s["stop_id"] for s in stops}

            with st.form("form_log_delay"):
                chosen_trip = st.selectbox("Operational Trip:", list(trip_opts.keys()))
                chosen_stop = st.selectbox("Delay Location (Bus Stop):", list(stop_opts.keys()))
                delay_mins = st.number_input("Delay Duration (minutes):", min_value=1, max_value=240, value=15, step=5)
                severity = st.selectbox("Severity Classification:", ["MINOR", "MODERATE", "MAJOR"])
                reason = st.text_input("Reason / Root Cause:", "Traffic congestion at junction")
                sub_delay = st.form_submit_button("Log Delay Event")

                if sub_delay:
                    try:
                        record_delay(trip_opts[chosen_trip], stop_opts[chosen_stop], delay_mins, reason, severity)
                        st.success("Delay event successfully recorded!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to record delay: {e}")

# ----------------------------------------------------------------------------
# TAB 2: SERVICE INCIDENTS & RESOLUTION
# ----------------------------------------------------------------------------
with tab_incidents:
    c_inc1, c_inc2 = st.columns([1.5, 1])

    with c_inc1:
        st.subheader("Reported Transit Disruptions")
        incidents = get_service_incidents()
        if incidents:
            df_inc = pd.DataFrame(incidents)
            st.dataframe(
                df_inc[["incident_id", "service_date", "route_code", "registration_no", "incident_type", "severity", "resolution_status", "description", "reported_at"]],
                use_container_width=True,
                height=320,
            )

            st.markdown("---")
            st.subheader("Update Incident Status")
            inc_map = {f"Incident #{i['incident_id']} - {i['incident_type']} ({i['route_code']}) [{i['resolution_status']}]": i["incident_id"] for i in incidents}
            chosen_inc_label = st.selectbox("Select Incident:", list(inc_map.keys()))
            new_res_stat = st.selectbox("New Resolution State:", ["OPEN", "INVESTIGATING", "RESOLVED"])

            if st.button("Update Resolution Status", type="secondary"):
                try:
                    update_incident_status(inc_map[chosen_inc_label], new_res_stat)
                    st.success("Incident status updated!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Status update failed: {e}")
        else:
            st.info("No service incidents reported.")

    with c_inc2:
        st.subheader("Log Service Incident")
        if trips:
            with st.form("form_log_incident"):
                chosen_trip_inc = st.selectbox("Affected Trip:", list(trip_opts.keys()), key="inc_trip_sel")
                inc_type = st.selectbox("Incident Type:", ["BREAKDOWN", "ACCIDENT", "TRAFFIC", "WEATHER", "OTHER"])
                inc_sev = st.selectbox("Severity Level:", ["LOW", "MEDIUM", "HIGH", "CRITICAL"], index=1)
                inc_desc = st.text_area("Incident Description:", "Alternator warning light triggered; bus inspected on roadside.")
                sub_inc = st.form_submit_button("Report Incident")

                if sub_inc:
                    try:
                        record_incident(trip_opts[chosen_trip_inc], inc_type, inc_desc, inc_sev)
                        st.success("Incident logged successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Incident reporting error: {e}")

# ----------------------------------------------------------------------------
# TAB 3: DELAY HOTSPOT ANALYTICS
# ----------------------------------------------------------------------------
with tab_hotspots:
    st.subheader("Top 5 Infrastructure Bottlenecks (Most Delayed Stops)")
    df_hot = get_most_delayed_stops(limit=10)
    if not df_hot.empty:
        st.dataframe(df_hot, use_container_width=True)
    else:
        st.info("No delay data available for hotspot analysis.")
