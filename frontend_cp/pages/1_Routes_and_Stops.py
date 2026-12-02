"""
Routes and Stops Management Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from config.database import get_connection_status
from services.route_service import (
    add_route,
    add_stop,
    add_stop_to_route,
    get_all_routes,
    get_all_stops,
    get_route_by_id,
    get_route_stops,
    remove_stop_from_route,
    update_route,
)
from utils.formatting import format_currency

st.set_page_config(page_title="Routes & Stops | Transit DBMS", page_icon="🗺️", layout="wide")
st.title("🗺️ Routes & Stops Management")
st.markdown("Manage public transit corridors, physical bus stops, and sequence ordering in 3NF.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_routes, tab_itinerary, tab_stops = st.tabs(["Transit Routes", "Route Itinerary & Stops", "Stop Inventory"])

# ----------------------------------------------------------------------------
# TAB 1: TRANSIT ROUTES
# ----------------------------------------------------------------------------
with tab_routes:
    c1, c2 = st.columns([1.5, 1])

    with c1:
        st.subheader("Public Transit Routes")
        search_route = st.text_input("🔍 Search Route by Code, Name, Source, or Destination:", "")
        routes = get_all_routes()

        if routes:
            df_r = pd.DataFrame(routes)
            if search_route:
                q = search_route.lower()
                df_r = df_r[
                    df_r["route_code"].str.lower().str.contains(q)
                    | df_r["route_name"].str.lower().str.contains(q)
                    | df_r["source"].str.lower().str.contains(q)
                    | df_r["destination"].str.lower().str.contains(q)
                ]
            st.dataframe(
                df_r[["route_id", "route_code", "route_name", "source", "destination", "distance_km", "estimated_duration_minutes", "base_fare", "status"]],
                use_container_width=True,
                height=350,
            )
        else:
            st.info("No routes recorded yet.")

    with c2:
        st.subheader("Add / Edit Transit Route")
        action = st.radio("Select Action:", ["Create New Route", "Modify Existing Route"], horizontal=True)

        if action == "Create New Route":
            with st.form("form_add_route"):
                code = st.text_input("Route Code (e.g. R-113):", "R-113")
                name = st.text_input("Route Name:", "Express Metro Feeder")
                src = st.text_input("Source Terminal:", "Shivajinagar Station")
                dst = st.text_input("Destination Terminal:", "Hinjewadi Megapolis")
                dist = st.number_input("Distance (km):", min_value=0.5, max_value=150.0, value=15.0, step=0.5)
                dur = st.number_input("Duration (minutes):", min_value=5, max_value=300, value=40, step=5)
                fare = st.number_input("Base Fare (₹):", min_value=5.0, max_value=200.0, value=25.0, step=5.0)
                status = st.selectbox("Route Status:", ["ACTIVE", "INACTIVE"])
                submitted = st.form_submit_button("Create Route")

                if submitted:
                    try:
                        add_route(code, name, src, dst, dist, dur, fare, status)
                        st.success(f"Route '{code}' created successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error creating route: {e}")

        else:
            if routes:
                r_options = {f"{r['route_code']} - {r['route_name']}": r["route_id"] for r in routes}
                selected_r_label = st.selectbox("Select Route to Edit:", list(r_options.keys()))
                sel_id = r_options[selected_r_label]
                r_data = get_route_by_id(sel_id)

                if r_data:
                    with st.form("form_edit_route"):
                        name_edit = st.text_input("Route Name:", r_data["route_name"])
                        src_edit = st.text_input("Source Terminal:", r_data["source"])
                        dst_edit = st.text_input("Destination Terminal:", r_data["destination"])
                        dist_edit = st.number_input("Distance (km):", value=float(r_data["distance_km"]), step=0.5)
                        dur_edit = st.number_input("Duration (minutes):", value=int(r_data["estimated_duration_minutes"]), step=5)
                        fare_edit = st.number_input("Base Fare (₹):", value=float(r_data["base_fare"]), step=5.0)
                        status_edit = st.selectbox("Status:", ["ACTIVE", "INACTIVE"], index=0 if r_data["status"] == "ACTIVE" else 1)
                        save_btn = st.form_submit_button("Save Changes")

                        if save_btn:
                            try:
                                update_route(sel_id, name_edit, src_edit, dst_edit, dist_edit, dur_edit, fare_edit, status_edit)
                                st.success("Route details updated successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Update failed: {e}")

# ----------------------------------------------------------------------------
# TAB 2: ROUTE ITINERARY & STOPS
# ----------------------------------------------------------------------------
with tab_itinerary:
    st.subheader("Sequential Route Stops (RouteStop Junction)")
    if routes:
        route_map = {f"{r['route_code']} - {r['route_name']}": r["route_id"] for r in routes}
        selected_for_stops = st.selectbox("Select Route to View Stops:", list(route_map.keys()), key="itin_route")
        active_route_id = route_map[selected_for_stops]

        r_stops = get_route_stops(active_route_id)
        c_itin1, c_itin2 = st.columns([1.6, 1])

        with c_itin1:
            st.markdown(f"**Stop Itinerary for {selected_for_stops}**")
            if r_stops:
                df_itin = pd.DataFrame(r_stops)
                st.dataframe(
                    df_itin[["stop_sequence", "stop_name", "locality", "distance_from_start_km", "estimated_minutes_from_start", "accessibility_available"]],
                    use_container_width=True,
                )
            else:
                st.warning("No stops associated with this route yet.")

        with c_itin2:
            st.markdown("**Add Stop to Route**")
            all_stops_list = get_all_stops()
            if all_stops_list:
                stop_choices = {f"{s['stop_code']} - {s['stop_name']} ({s['locality']})": s["stop_id"] for s in all_stops_list}
                next_seq = (len(r_stops) + 1) if r_stops else 1

                with st.form("form_add_routestop"):
                    chosen_stop = st.selectbox("Select Bus Stop:", list(stop_choices.keys()))
                    seq_num = st.number_input("Sequence Number:", min_value=1, value=next_seq)
                    dist_start = st.number_input("Distance from Start (km):", min_value=0.0, value=round(next_seq * 2.5, 2))
                    mins_start = st.number_input("Minutes from Start:", min_value=0, value=int(next_seq * 7))
                    add_btn = st.form_submit_button("Assign Stop to Route")

                    if add_btn:
                        try:
                            add_stop_to_route(active_route_id, stop_choices[chosen_stop], seq_num, dist_start, mins_start)
                            st.success("Stop added to route itinerary!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Cannot add stop: {e}")

            # Option to remove a stop
            if r_stops:
                st.markdown("**Remove Stop from Route**")
                remove_choices = {f"Seq #{rs['stop_sequence']}: {rs['stop_name']}": rs["stop_id"] for rs in r_stops}
                stop_to_remove = st.selectbox("Select Stop to Remove:", list(remove_choices.keys()))
                if st.button("Remove Selected Stop", type="secondary"):
                    try:
                        remove_stop_from_route(active_route_id, remove_choices[stop_to_remove])
                        st.success("Stop removed from route.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Remove failed: {e}")

# ----------------------------------------------------------------------------
# TAB 3: STOP INVENTORY
# ----------------------------------------------------------------------------
with tab_stops:
    c_s1, c_s2 = st.columns([1.5, 1])

    with c_s1:
        st.subheader("Physical Bus Stop Registry")
        all_stops = get_all_stops()
        if all_stops:
            st.dataframe(pd.DataFrame(all_stops), use_container_width=True, height=400)
        else:
            st.info("No stops registered.")

    with c_s2:
        st.subheader("Register New Bus Stop")
        with st.form("form_new_stop"):
            s_code = st.text_input("Stop Code (e.g. STP036):", "STP036")
            s_name = st.text_input("Stop Name:", "Shivaji Nagar Metro Gate 2")
            s_loc = st.text_input("Locality / Area:", "Shivajinagar")
            s_lat = st.number_input("Latitude (DD.dddd):", value=18.5320, format="%.6f")
            s_lon = st.number_input("Longitude (DD.dddd):", value=73.8450, format="%.6f")
            s_acc = st.checkbox("Wheelchair / Accessibility Friendly", value=True)
            submit_stop = st.form_submit_button("Register Bus Stop")

            if submit_stop:
                try:
                    add_stop(s_code, s_name, s_loc, s_lat, s_lon, s_acc)
                    st.success(f"Stop '{s_code}' added to database!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Registration failed: {e}")
