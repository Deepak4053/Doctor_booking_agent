import sqlite3
import streamlit as st

from agents.booking_agent import process_message
from agents.llm_utils import configured
from agents.state import create_initial_state
from data.db import init_db
from services import appointments


def handle_user_input(message):
    st.session_state.state = process_message(st.session_state.state, message)


def new_chat():
    st.session_state.state = create_initial_state()
    handle_user_input("Hi")


def booking():
    if "state" not in st.session_state:
        new_chat()
    state = st.session_state.state
    with st.sidebar:
        st.subheader("Your selection")
        for field in ("doctor", "date", "slot"):
            st.write(state.get("selected_" + field) or f"Choose {field}")
        st.button("Start over", on_click=new_chat)
        st.divider()
        st.subheader("Agent activity")
        st.caption("Last eight turns · tool events and outcomes")
        for i, events in enumerate(reversed(state.get("trace_history", []))):
            with st.expander(
                "Latest turn" if not i else f"{i} turn(s) ago", expanded=i == 0
            ):
                for event in events:
                    st.text(event)
    st.caption(
        "Gemini enabled · Free-text scheduling requests go to Google. Enter contact details only when prompted."
        if configured()
        else "Local mode · Try “Earliest dermatologist” or “Dr. Verma tomorrow at 1 PM”."
    )
    for message in state["messages"]:
        with st.chat_message(message["role"]):
            st.text(message["content"])
    options = state["available_options"]
    if options:
        cols = st.columns(min(3, len(options)))
        for i, option in enumerate(options):
            cols[i % 3].button(
                option,
                key=f"{state['stage']}-{option}",
                on_click=handle_user_input,
                args=(option,),
                use_container_width=True,
            )
    if state["stage"] in ("completed", "cancelled"):
        if state["booking_id"]:
            st.caption(
                "Save this ID and use it with your phone number under Manage visit."
            )
            st.code(state["booking_id"], language=None)
        st.button("New booking", on_click=new_chat)
    elif prompt := st.chat_input(
        "Type your answer or say “cancel” to discard this draft"
    ):
        handle_user_input(prompt)
        st.rerun()


def clear_visit():
    st.session_state.pop("visit", None)
    st.session_state.pop("review", None)


def manage():
    st.subheader("Manage an existing visit")
    st.caption(
        "Lookup and changes stay local. Use the full booking ID and the original phone number."
    )
    if "visit" not in st.session_state:
        with st.form("lookup", clear_on_submit=True):
            reference = st.text_input("Booking ID").strip()
            phone = st.text_input("Phone number", type="password").strip()
            if st.form_submit_button("Find appointment"):
                visit = appointments.lookup(reference, phone)
                st.session_state.visit = (reference, phone, visit)
                st.rerun()
        return
    reference, phone, visit = st.session_state.visit
    st.info(f"{visit['name']} · {visit['day']} at {visit['time']}")
    if "review" in st.session_state:
        target = st.session_state.review
        label = (
            f"Move to {target[0]} at {target[1]}"
            if target
            else "Cancel this appointment"
        )
        st.warning(label + "?")
        if st.button("Confirm change", type="primary"):
            appointments.change(
                reference, phone, visit, approved=True, destination=target
            )
            clear_visit()
            st.success(
                f"Moved to {target[0]} at {target[1]}. Your booking ID stays the same."
                if target
                else "Appointment cancelled. The slot is available again."
            )
            return
        st.button("Keep appointment", on_click=clear_visit)
        return
    day = st.selectbox("New date", appointments.days())
    slots = appointments.available(visit["doctor"], visit["hours"], day)
    if slots:
        slot = st.selectbox("New time", slots)
        if st.button("Review reschedule"):
            st.session_state.review = (day, slot)
            st.rerun()
    else:
        st.caption("No other times available on this date.")
    if st.button("Review cancellation"):
        st.session_state.review = None
        st.rerun()
    st.button("Close", on_click=clear_visit)


def run_chat_ui():
    st.set_page_config(page_title="CarePlus · Appointments", page_icon="📅")
    init_db()
    st.title("CarePlus Clinic")
    st.caption("Scheduling demo · Use fictional patient details only")
    mode = st.radio(
        "Task",
        ["Book a visit", "Manage visit"],
        horizontal=True,
        label_visibility="collapsed",
        on_change=clear_visit,
    )
    if mode == "Book a visit":
        booking()
    else:
        try:
            manage()
        except ValueError as exc:
            clear_visit()
            st.error(str(exc))
            st.button("Try again")
        except sqlite3.Error:
            clear_visit()
            st.error("Could not access the schedule. Check your visit before retrying.")
            st.button("Try again")
