if __name__ == "__main__":
    from data.db import init_db
    init_db()
    from pathlib import Path
    import sys

    # Allow running directly
    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))

    from services.doctor_service import get_specialities_list, generate_time_slots
    from services.booking_service import confirm_booking


    # Get specialities
    specialities = get_specialities_list()
    print("Available specialities:", specialities)


    # Generate slots
    slots = generate_time_slots("11:00-16:00")
    print("Available slots:", slots)


    # Test booking
    print("\n--- Testing Booking ---")

    response = confirm_booking(
        doctor_id="D2",
        customer_name="Deepak",
        customer_phone="9876543210",
        time_slot="4:00 PM"
    )

    if response["status"] == "success":
        print(f"✅ Booking confirmed! ID: {response['booking_id']}")
    else:
        print(f"❌ Booking failed: {response['message']}")