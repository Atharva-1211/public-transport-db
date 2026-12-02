"""
Fleet Vehicles and Drivers Management Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from datetime import date
from config.database import get_connection_status
from services.bus_service import (
    add_bus,
    add_depot,
    add_driver,
    get_all_buses,
    get_all_depots,
    get_all_drivers,
    get_bus_availability_overview,
    update_bus,
    update_driver,
)

st.set_page_config(page_title="Buses & Drivers | Transit DBMS", page_icon="🚍", layout="wide")
st.title("🚍 Bus Fleet & Driver Management")
st.markdown("Manage vehicle inventory, depot allocations, professional driver rosters, and license compliance.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_fleet, tab_drivers, tab_depots = st.tabs(["Bus Fleet", "Driver Roster", "Depot Facilities"])

# ----------------------------------------------------------------------------
# TAB 1: BUS FLEET
# ----------------------------------------------------------------------------
with tab_fleet:
    c_b1, c_b2 = st.columns([1.6, 1])

    with c_b1:
        st.subheader("Vehicle Inventory & Dispatch Availability")
        buses = get_bus_availability_overview()
        if buses:
            df_b = pd.DataFrame(buses)
            search_reg = st.text_input("🔍 Filter Bus by Registration No or Model:", "")
            if search_reg:
                q = search_reg.lower()
                df_b = df_b[df_b["registration_no"].str.lower().str.contains(q) | df_b["bus_model"].str.lower().str.contains(q)]

            st.dataframe(
                df_b[["bus_id", "registration_no", "bus_model", "capacity", "current_bus_status", "depot_name", "active_maintenance_count", "is_eligible_for_dispatch"]],
                use_container_width=True,
                height=350,
            )
        else:
            st.info("No buses registered.")

    with c_b2:
        st.subheader("Register / Edit Bus")
        depots = get_all_depots()
        if not depots:
            st.warning("Please create at least one depot before registering buses.")
        else:
            depot_options = {d["depot_name"]: d["depot_id"] for d in depots}
            bus_action = st.radio("Action:", ["Register New Bus", "Edit Bus Details"], horizontal=True)

            if bus_action == "Register New Bus":
                with st.form("form_add_bus"):
                    reg = st.text_input("Registration No (e.g. MH-12-RN-1016):", "MH-12-RN-1016")
                    model = st.text_input("Bus Model:", "Tata Starbus Ultra 40")
                    cap = st.number_input("Seating Capacity:", min_value=10, max_value=100, value=40, step=5)
                    dep = st.selectbox("Assigned Depot:", list(depot_options.keys()))
                    p_date = st.date_input("Purchase Date:", date(2024, 1, 1))
                    status = st.selectbox("Initial Status:", ["AVAILABLE", "IN_SERVICE", "MAINTENANCE", "INACTIVE"])
                    b_submit = st.form_submit_button("Register Bus")

                    if b_submit:
                        try:
                            add_bus(reg, model, cap, depot_options[dep], str(p_date), status)
                            st.success(f"Bus '{reg}' added to database!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Registration failed: {e}")
            else:
                raw_buses = get_all_buses()
                if raw_buses:
                    b_map = {f"{b['registration_no']} ({b['bus_model']})": b for b in raw_buses}
                    sel_b_label = st.selectbox("Select Bus to Modify:", list(b_map.keys()))
                    chosen_b = b_map[sel_b_label]

                    with st.form("form_edit_bus"):
                        e_reg = st.text_input("Registration No:", chosen_b["registration_no"])
                        e_model = st.text_input("Model:", chosen_b["bus_model"])
                        e_cap = st.number_input("Capacity:", value=int(chosen_b["capacity"]), step=5)
                        e_dep = st.selectbox("Depot:", list(depot_options.keys()), index=list(depot_options.values()).index(chosen_b["depot_id"]))
                        e_status = st.selectbox("Status:", ["AVAILABLE", "IN_SERVICE", "MAINTENANCE", "INACTIVE"], index=["AVAILABLE", "IN_SERVICE", "MAINTENANCE", "INACTIVE"].index(chosen_b["status"]))
                        save_b = st.form_submit_button("Save Bus Changes")

                        if save_b:
                            try:
                                update_bus(chosen_b["bus_id"], e_reg, e_model, e_cap, depot_options[e_dep], e_status)
                                st.success("Bus updated successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Update failed: {e}")

# ----------------------------------------------------------------------------
# TAB 2: DRIVER ROSTER
# ----------------------------------------------------------------------------
with tab_drivers:
    c_d1, c_d2 = st.columns([1.6, 1])

    with c_d1:
        st.subheader("Driver Personnel & License Expiry Alerts")
        drivers = get_all_drivers()
        if drivers:
            df_dr = pd.DataFrame(drivers)
            search_dr = st.text_input("🔍 Search Driver by Name, Code, or Phone:", "")
            if search_dr:
                q = search_dr.lower()
                df_dr = df_dr[df_dr["driver_name"].str.lower().str.contains(q) | df_dr["employee_code"].str.lower().str.contains(q)]

            # Alert if any driver license is expiring within 90 days or expired
            expiring = df_dr[df_dr["days_until_expiry"] <= 90]
            if not expiring.empty:
                st.warning(f"⚠️ **License Compliance Notice:** {len(expiring)} driver(s) have licenses expiring within 90 days or already expired!")

            st.dataframe(
                df_dr[["driver_id", "employee_code", "driver_name", "phone", "license_number", "license_expiry", "days_until_expiry", "employment_status"]],
                use_container_width=True,
                height=350,
            )
        else:
            st.info("No drivers registered.")

    with c_d2:
        st.subheader("Add / Update Driver")
        dr_action = st.radio("Driver Action:", ["Add New Driver", "Update Existing Driver"], horizontal=True)

        if dr_action == "Add New Driver":
            with st.form("form_add_dr"):
                code = st.text_input("Employee Code (e.g. DRV021):", "DRV021")
                name = st.text_input("Driver Name:", "Avinash Kulkarni")
                phone = st.text_input("Phone Number:", "+91-9822010021")
                lic_no = st.text_input("Commercial License No:", "MH12-2024-00121")
                lic_cat = st.selectbox("License Category:", ["HEAVY_PASSENGER_VEHICLE", "COMMERCIAL_HEAVY", "MEDIUM_PASSENGER"])
                lic_exp = st.date_input("License Expiry Date:", date(2028, 12, 31))
                emp_stat = st.selectbox("Employment Status:", ["ACTIVE", "ON_LEAVE", "INACTIVE"])
                hire = st.date_input("Hire Date:", date.today())
                sub_dr = st.form_submit_button("Add Driver to Roster")

                if sub_dr:
                    try:
                        add_driver(code, name, phone, lic_no, lic_cat, str(lic_exp), emp_stat, str(hire))
                        st.success(f"Driver '{name}' enrolled successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Enrollment failed: {e}")
        else:
            if drivers:
                dr_map = {f"{d['employee_code']} - {d['driver_name']}": d for d in drivers}
                sel_dr_label = st.selectbox("Select Driver to Update:", list(dr_map.keys()))
                chosen_dr = dr_map[sel_dr_label]

                with st.form("form_edit_dr"):
                    u_name = st.text_input("Driver Name:", chosen_dr["driver_name"])
                    u_phone = st.text_input("Phone Number:", chosen_dr["phone"] or "")
                    u_exp = st.date_input("License Expiry Date:", chosen_dr["license_expiry"])
                    u_stat = st.selectbox("Status:", ["ACTIVE", "ON_LEAVE", "INACTIVE"], index=["ACTIVE", "ON_LEAVE", "INACTIVE"].index(chosen_dr["employment_status"]))
                    save_dr = st.form_submit_button("Update Driver Record")

                    if save_dr:
                        try:
                            update_driver(chosen_dr["driver_id"], u_name, u_phone, str(u_exp), u_stat)
                            st.success("Driver updated successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Update failed: {e}")

# ----------------------------------------------------------------------------
# TAB 3: DEPOT FACILITIES
# ----------------------------------------------------------------------------
with tab_depots:
    c_dp1, c_dp2 = st.columns([1.5, 1])

    with c_dp1:
        st.subheader("Transit Terminals & Depots")
        all_depots = get_all_depots()
        if all_depots:
            st.dataframe(pd.DataFrame(all_depots), use_container_width=True)
        else:
            st.info("No depots found.")

    with c_dp2:
        st.subheader("Add Transit Depot")
        with st.form("form_add_depot"):
            d_name = st.text_input("Depot Name:", "North Terminal - Chakan")
            d_loc = st.text_input("Location Address:", "Chakan MIDC Phase 1, Pune")
            d_phone = st.text_input("Contact Phone:", "+91-20-25661005")
            d_cap = st.number_input("Vehicle Capacity:", min_value=10, max_value=200, value=50, step=10)
            sub_depot = st.form_submit_button("Create Depot")

            if sub_depot:
                try:
                    add_depot(d_name, d_loc, d_phone, d_cap)
                    st.success("Depot created successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Depot creation failed: {e}")
