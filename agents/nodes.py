import uuid
import re
from datetime import datetime, timedelta
from services.doctor_service import (
    get_doctor_info,
    get_specialities_list,
    generate_time_slots
)
from data.db import get_bookings_by_doctor_and_date, save_new_booking
def greeting_node(state):
    state["messages"].append({
        "role": "assistant",
        "content": "Hello! Welcome to AI Clinic. How can I help you today?"
    })

    state["available_options"] = ["Book Appointment", "Cancel"]
    state["stage"] = "greeting"
    return state

# specialities
def select_speciality_node(state):
    specialities = get_specialities_list()

    state["messages"].append({
        "role": "assistant",
        "content": "Please choose a speciality"
    })

    state["available_options"] = specialities
    state["stage"] = "select_speciality"
    return state

def select_doctor_node(state):
    doctors = get_doctor_info(state["selected_speciality"])
    if not doctors:
        state["messages"].append({
            "role": "assistant",
            "content": "No doctors available for this speciality."
        })
        state["available_options"] = []
        return state
    options = [doc["doctor_name"] for doc in doctors]
    state["messages"].append({
        "role": "assistant",
        "content": f"Doctors available for {state['selected_speciality']}"
    })

    state["available_options"] = options
    state["stage"] = "select_doctor"
    return state

def select_date_node(state):
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    day_after = today + timedelta(days=2)

    # Format options to show the label and the actual date
    options = [
        f"Tomorrow ({tomorrow.strftime('%Y-%m-%d')})",
        f"Day After ({day_after.strftime('%Y-%m-%d')})"
    ]

    state["messages"].append({
        "role": "assistant",
        "content": "Select appointment date"
    })

    state["available_options"] = options
    state["stage"] = "select_date"
    return state

def select_slot_node(state):
    # ✅ get selected doctor info
    doctors = get_doctor_info(state["selected_speciality"])

    selected_doc = next(
        (doc for doc in doctors if doc["doctor_name"] == state["selected_doctor"]),
        None
    )
    if not selected_doc:
        state["messages"].append({
            "role": "assistant",
            "content": "Doctor not found."
        })
        return state

    # generate slots
    slots = generate_time_slots(selected_doc["office_timing"])
    raw_date_string = state["selected_date"]
    if "(" in raw_date_string and ")" in raw_date_string:
        selected_date = raw_date_string.split("(")[1].replace(")", "").strip()
    else:
        selected_date = raw_date_string  # Fallback just in case

    #  get already booked slots
    booked = get_bookings_by_doctor_and_date(
        selected_doc["doctor_id"],
        selected_date
    )
    # convert booked slots to display format
    booked_display = []
    for t in booked:
        hour = int(t.split(":")[0])
        suffix = "AM" if hour < 12 else "PM"
        display = hour if hour <= 12 else hour - 12
        booked_display.append(f"{display}:00 {suffix}")

    # remove booked slots
    available_slots = [s for s in slots if s not in booked_display]

    if not available_slots:
        state["messages"].append({
            "role": "assistant",
            "content": "No slots available for this date."
        })
        state["available_options"] = []
        return state

    state["messages"].append({
        "role": "assistant",
        "content": "Select available time slot"
    })

    state["available_options"] = available_slots
    state["stage"] = "select_slot"
    return state


def confirm_node(state):
    state["messages"].append({
        "role": "assistant",
        "content": f"""
Please confirm your booking:

👨‍⚕️ Doctor: {state['selected_doctor']}
📅 Date: {state['selected_date']}
⏰ Time: {state['selected_slot']}
"""
    })

    state["available_options"] = ["Yes", "No"]
    state["stage"] = "confirm"
    return state

def collect_name_node(state):
    state["messages"].append({
        "role": "assistant",
        "content": "Please enter your full name:"
    })

    state["available_options"] = []
    state["stage"] = "collect_name"
    return state

# collect_phone
def collect_phone_node(state):
    state["messages"].append({
        "role": "assistant",
        "content": f"Thanks {state.get('customer_name', '')}! Finally, please enter your phone number:"
    })

    state["available_options"] = []
    state["stage"] = "collect_phone"
    return state

def completed_node(state):
    booking_id = str(uuid.uuid4())[:8]

    # 1. Package the data for the database
    booking_data = {
        "booking_id": booking_id,
        "doctor_name": state['selected_doctor'],
        "speciality": state['selected_speciality'],
        "appointment_date": state['selected_date'],
        "time_slot": state['selected_slot'],
        "patient_name": state.get('customer_name', 'Unknown'),
        "patient_phone": state.get('customer_phone', 'Unknown'),
        "status": "confirmed"
    }

    # 2. Try to save to DB and set a status message
    try:
        save_new_booking(booking_data)
        db_status = "✅ Successfully saved to database."
    except Exception as e:
        # Fails gracefully if the DB isn't perfectly set up yet
        db_status = f"⚠️ Database warning: {str(e)}"

    # 3. Build the final output message
    msg = f"""
✅ Booking Confirmed!

👨‍⚕️ Doctor: {state['selected_doctor']}
📅 Date: {state['selected_date']}
⏰ Time: {state['selected_slot']}
🧑 Patient: {state.get('customer_name', '')}
📱 Phone: {state.get('customer_phone', '')}

🆔 Booking ID: {booking_id}
{db_status}
"""
    state["messages"].append({
        "role": "assistant",
        "content": msg
    })
    state["booking_id"] = booking_id
    state["stage"] = "completed"
    state["available_options"] = ["New Booking"]
    return state

def cancelled_node(state):
    state["messages"].append({
        "role": "assistant",
        "content": "❌ Booking cancelled."
    })

    state["stage"] = "cancelled"
    state["available_options"] = ["Book Appointment"]
    return state