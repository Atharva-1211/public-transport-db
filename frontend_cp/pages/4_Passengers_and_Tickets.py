"""
Passenger Registry and Ticket Booking Page
Intelligent Public Transport Management System
"""

import streamlit as st
import pandas as pd
from config.database import get_connection_status
from services.passenger_service import (
    get_all_passengers,
    get_passenger_by_id,
    get_passenger_ticket_history,
    register_passenger,
)
from services.ticket_service import (
    book_ticket,
    cancel_ticket,
    get_recent_tickets,
    get_trip_capacity_status,
)
from services.trip_service import get_all_trips
from utils.formatting import format_currency

st.set_page_config(page_title="Passengers & Tickets | Transit DBMS", page_icon="🎫", layout="wide")
st.title("🎫 Passenger Commuters & Ticket Reservations")
st.markdown("ACID-compliant ticket booking, concurrency locking (`FOR UPDATE`), real-time capacity checks, and cancellations.")

db_ok, msg = get_connection_status()
if not db_ok:
    st.error(f"Database connection offline: {msg}")
    st.stop()

tab_book, tab_passengers, tab_history, tab_cancel = st.tabs(
    ["Book Ticket (ACID Transaction)", "Commuter Registry", "Passenger Travel History", "Ticket Cancellation & Refunds"]
)

# ----------------------------------------------------------------------------
# TAB 1: BOOK TICKET (ACID TRANSACTION)
# ----------------------------------------------------------------------------
with tab_book:
    st.subheader("Reserve Transit Ticket")
    trips = get_all_trips(status="SCHEDULED") + get_all_trips(status="IN_PROGRESS")
    passengers = get_all_passengers()

    if not trips:
        st.warning("No scheduled or in-progress trips available for booking. Dispatch a trip from Schedules first.")
    elif not passengers:
        st.warning("No registered passengers available. Please register a commuter first.")
    else:
        trip_options = {
            f"Trip #{t['trip_id']} - {t['service_date']} | {t['route_code']} ({t['departure_time']}) Bus: {t['registration_no']} [{t['status']}]": t["trip_id"]
            for t in trips
        }
        passenger_options = {
            f"{p['passenger_code']} - {p['passenger_name']} ({p['passenger_category']})": p["passenger_id"]
            for p in passengers
        }

        col_left, col_right = st.columns([1.2, 1])

        with col_left:
            chosen_trip_label = st.selectbox("1. Select Eligible Trip:", list(trip_options.keys()))
            selected_trip_id = trip_options[chosen_trip_label]

            # Fetch live capacity details under lockable conditions
            try:
                cap_info = get_trip_capacity_status(selected_trip_id)
            except Exception as e:
                st.error(f"Error fetching trip capacity: {e}")
                st.stop()

            st.markdown(
                f"""
                <div style="background:#F8FAFC; border:1px solid #CBD5E1; border-radius:8px; padding:15px; margin: 10px 0;">
                    <div style="font-weight:700; color:#0F172A; font-size:1.1rem;">Trip Details: {cap_info['route_code']} - {cap_info['route_name']}</div>
                    <div style="margin-top:6px; color:#334155;">
                        <b>Service Date:</b> {cap_info['service_date']} &bull; <b>Status:</b> {cap_info['trip_status']}<br>
                        <b>Vehicle:</b> {cap_info['registration_no']} &bull; <b>Fare:</b> {format_currency(cap_info['base_fare'])}<br>
                        <b>Capacity:</b> Total: {cap_info['total_capacity']} | Booked: {cap_info['booked_count']} | <span style="color:#059669; font-weight:700;">Remaining: {cap_info['remaining_seats']} seats</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if cap_info["is_full"]:
                st.error("🚨 This trip is completely full! Capacity check prevents further bookings.")

        with col_right:
            st.markdown("**2. Reservation Details**")
            with st.form("form_book_ticket"):
                chosen_pass_label = st.selectbox("Select Commuter:", list(passenger_options.keys()))
                payment_method = st.selectbox("Payment Method:", ["UPI", "CASH", "CARD", "OTHER"])
                confirm_fare = st.number_input("Fare (INR):", value=float(cap_info["base_fare"]), step=5.0)

                book_btn = st.form_submit_button("Confirm Booking (Execute Transaction)", type="primary", disabled=cap_info["is_full"])

                if book_btn:
                    try:
                        res = book_ticket(
                            trip_id=selected_trip_id,
                            passenger_id=passenger_options[chosen_pass_label],
                            payment_method=payment_method,
                            custom_fare=confirm_fare,
                        )
                        st.success(f"🎉 Ticket Issued: **{res['ticket_number']}**")
                        st.info(f"Passenger: {res['passenger_name']} | Remaining Seats: {res['remaining_seats']}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Transaction Rollback: {e}")

# ----------------------------------------------------------------------------
# TAB 2: COMMUTER REGISTRY
# ----------------------------------------------------------------------------
with tab_passengers:
    c_p1, c_p2 = st.columns([1.5, 1])

    with c_p1:
        st.subheader("Commuter Directory")
        p_search = st.text_input("🔍 Search Passenger by Name or Code:", "", key="p_search_input")
        pass_list = get_all_passengers(search_query=p_search)
        if pass_list:
            st.dataframe(pd.DataFrame(pass_list), use_container_width=True, height=380)
        else:
            st.info("No passengers found.")

    with c_p2:
        st.subheader("Register New Commuter")
        with st.form("form_reg_passenger"):
            p_name = st.text_input("Full Name:", "Vikram Singhania")
            p_phone = st.text_input("Phone Number:", "+91-9822010199")
            p_email = st.text_input("Email Address:", "vikram.singhania@example.com")
            p_cat = st.selectbox("Passenger Category:", ["REGULAR", "STUDENT", "SENIOR", "OTHER"])
            sub_pass = st.form_submit_button("Register Passenger")

            if sub_pass:
                try:
                    register_passenger(p_name, p_phone, p_email, p_cat)
                    st.success(f"Passenger '{p_name}' registered successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Registration failed: {e}")

# ----------------------------------------------------------------------------
# TAB 3: PASSENGER TRAVEL HISTORY
# ----------------------------------------------------------------------------
with tab_history:
    st.subheader("Passenger Travel History & Ticketing Records")
    if passengers:
        hist_p_options = {f"{p['passenger_code']} - {p['passenger_name']}": p["passenger_id"] for p in passengers}
        hist_p_label = st.selectbox("Select Passenger:", list(hist_p_options.keys()), key="hist_p_choice")
        hist_p_id = hist_p_options[hist_p_label]

        hist_records = get_passenger_ticket_history(hist_p_id)
        if hist_records:
            st.dataframe(pd.DataFrame(hist_records), use_container_width=True)
        else:
            st.info("This passenger has not booked any transit tickets yet.")

# ----------------------------------------------------------------------------
# TAB 4: TICKET CANCELLATION & REFUNDS
# ----------------------------------------------------------------------------
with tab_cancel:
    st.subheader("Ticket Cancellation & Refund Processing")
    st.markdown("Cancelled or refunded tickets are formally excluded from earned transit revenue.")
    recent_tkts = get_recent_tickets(limit=30)

    if recent_tkts:
        cancellable = [t for t in recent_tkts if t["travel_status"] == "BOOKED"]
        if cancellable:
            tkt_cancel_map = {
                f"{t['ticket_number']} | Passenger: {t['passenger_name']} | Route: {t['route_code']} | Fare: {format_currency(t['fare'])}": t["ticket_id"]
                for t in cancellable
            }
            chosen_tkt_label = st.selectbox("Select Active Ticket to Cancel:", list(tkt_cancel_map.keys()))
            cancel_id = tkt_cancel_map[chosen_tkt_label]
            cancel_reason = st.text_input("Reason for Cancellation / Refund:", "Commuter schedule change")

            if st.button("Confirm Ticket Cancellation", type="secondary"):
                try:
                    cancel_ticket(cancel_id, cancel_reason)
                    st.success("Ticket successfully cancelled and marked for refund.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Cancellation error: {e}")
        else:
            st.info("No active 'BOOKED' tickets eligible for cancellation in recent transactions.")

        st.markdown("---")
        st.subheader("Recent Ticketing Audit Log")
        st.dataframe(pd.DataFrame(recent_tkts), use_container_width=True, height=280)
    else:
        st.info("No ticketing transactions found.")
