"""Shared scheduling rules. Only the application may change existing visits."""

from datetime import date, timedelta, datetime
from data import db
from services.doctor_service import generate_time_slots, parse_time_slot


def days():
    today = date.today()
    return [(today + timedelta(days=i)).isoformat() for i in (1, 2)]


def available(doctor_id, hours, day):
    taken = db.get_bookings_by_doctor_and_date(doctor_id, day)
    return [s for s in generate_time_slots(hours) if parse_time_slot(s) not in taken]


def lookup(reference, phone):
    with db.get_connection() as conn:
        return find(conn, reference, phone)


def find(conn, reference, phone):
    row = conn.execute(
        """
        SELECT b.doctor_id, d.doctor_name, d.office_timing,
               b.appointment_date, b.appointment_time
        FROM bookings b JOIN doctors d USING(doctor_id)
        JOIN customers c USING(customer_id)
        WHERE b.booking_id=? AND c.phone=? AND upper(b.status)='CONFIRMED'
    """,
        (reference, phone),
    ).fetchone()
    if not row:
        raise ValueError(
            "Check the booking ID and phone number for an active appointment."
        )
    doctor, name, hours, day, slot = row
    time = db.normalize_time(slot)
    if datetime.fromisoformat(f"{day}T{time}") <= datetime.now():
        raise ValueError("This appointment has already started.")
    return dict(doctor=doctor, name=name, hours=hours, day=day, time=time)


def change(reference, phone, reviewed, *, approved, destination=None):
    """Recheck the reviewed visit under a write lock. None means cancellation."""
    if approved is not True:
        raise ValueError("Review and confirm the change first.")
    with db.get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = find(conn, reference, phone)
        if current != reviewed:
            raise ValueError("The appointment changed. Look it up again.")
        if destination is None:
            # Archive separately so the original UNIQUE constraint frees this slot.
            conn.execute("""CREATE TABLE IF NOT EXISTS cancellations(
                booking_id TEXT PRIMARY KEY, doctor_id TEXT, appointment_date TEXT,
                appointment_time TEXT, cancelled_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute(
                """INSERT INTO cancellations
                (booking_id, doctor_id, appointment_date, appointment_time)
                SELECT booking_id, doctor_id, appointment_date, appointment_time
                FROM bookings WHERE booking_id=?""",
                (reference,),
            )
            conn.execute("DELETE FROM bookings WHERE booking_id=?", (reference,))
            return
        day, slot = destination
        if day not in days() or slot not in available(
            current["doctor"], current["hours"], day
        ):
            raise ValueError("That slot is unavailable. Choose another time.")
        conn.execute(
            """UPDATE bookings SET appointment_date=?, appointment_time=?
                        WHERE booking_id=?""",
            (day, parse_time_slot(slot), reference),
        )
