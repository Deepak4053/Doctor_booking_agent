import uuid
from datetime import datetime
from data.db import (
    create_customer,
    create_booking,
    get_customer_by_phone,
    get_bookings_by_doctor_and_date,
    get_booking_by_id
)
from services.doctor_service import parse_time_slot
def get_or_create_customer(name, phone):
    """Get existing customer or create new one."""
    customer = get_customer_by_phone(phone)
    if customer:
        return customer[0]  # existing customer_id

    # create new customer (DB generates ID)
    customer_id = create_customer(name, phone)
    return customer_id

def get_available_slots(doctor_id, office_timing):
    """Get available time slots for today."""
    from services.doctor_service import generate_time_slots
    today = datetime.now().strftime("%Y-%m-%d")
    all_slots = generate_time_slots(office_timing)
    # already booked times (24h format like "13:00")
    booked_times = get_bookings_by_doctor_and_date(doctor_id, today)
    available = []
    for slot in all_slots:
        slot_24h = parse_time_slot(slot)
        if slot_24h not in booked_times:
            available.append(slot)

    return available

def confirm_booking(
        doctor_id,
        customer_name,
        customer_phone,
        time_slot,
        appointment_date=None
):
    """Confirm a booking."""

    # Step 1: Get/Create customer
    customer_id = get_or_create_customer(customer_name, customer_phone)
    # Step 2: Handle date
    if not appointment_date:
        appointment_date = datetime.now().strftime("%Y-%m-%d")
    # Step 3: Convert slot → 24h format
    appointment_time = parse_time_slot(time_slot)
    booked = get_bookings_by_doctor_and_date(doctor_id, appointment_date)

    if appointment_time in booked:
        return {
            "status": "failed",
            "message": "Slot already booked"
        }

    booking_id = create_booking(
        doctor_id,
        customer_id,
        appointment_date,
        appointment_time
    )

    #  Return response
    return {
        "status": "success",
        "booking_id": booking_id,
        "doctor_id": doctor_id,
        "date": appointment_date,
        "time": time_slot
    }

def get_booking_details(booking_id):
    """Fetch booking details by ID."""

    booking = get_booking_by_id(booking_id)
    if not booking:
        return None
    return {
        "booking_id": booking[0],
        "doctor_id": booking[1],
        "customer_id": booking[2],
        "date": booking[3],
        "time": booking[4],
        "status": booking[5]
    }