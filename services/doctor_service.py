from data.db import get_all_doctors, get_doctor_by_speciality

def get_specialities_list():
    doctors = get_all_doctors()
    return list(set([doc[2].strip() for doc in doctors]))

def get_doctor_info(speciality):
    doctors = get_doctor_by_speciality(speciality)

    if not doctors:
        return []

    result = []
    for doc in doctors:
        result.append({
            "doctor_id": doc[0],
            "doctor_name": doc[1],
            "speciality": doc[2].strip(),
            "office_timing": doc[3]
        })

    return result

def generate_time_slots(office_timing):
    start, end = [t.strip() for t in office_timing.split("-")]
    start_h = int(start.split(":")[0])
    end_h = int(end.split(":")[0])

    slots = []
    for h in range(start_h, end_h):
        suffix = "AM" if h < 12 else "PM"
        display = h if h <= 12 else h - 12
        slots.append(f"{display}:00 {suffix}")

    return slots
def parse_time_slot(slot_str):
    """Convert '1:00 PM' → '13:00' (24-hour format)"""

    time_part, suffix = slot_str.split(" ")
    hour, minute = time_part.split(":")
    hour = int(hour)

    if suffix == "PM" and hour != 12:
        hour += 12
    elif suffix == "AM" and hour == 12:
        hour = 0

    return f"{hour:02d}:{minute}"