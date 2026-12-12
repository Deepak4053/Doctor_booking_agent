# Improved clinic_db.py
import sqlite3
import os
import uuid
DB_PATH = os.path.join(os.path.dirname(__file__), "clinic.db")
def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors(
            doctor_id TEXT PRIMARY KEY,
            doctor_name TEXT NOT NULL,
            speciality TEXT NOT NULL,
            office_timing TEXT NOT NULL
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS customers(
            customer_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings(
            booking_id TEXT PRIMARY KEY,
            doctor_id TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            status TEXT NOT NULL,
            UNIQUE(doctor_id, appointment_date, appointment_time),
            FOREIGN KEY(doctor_id) REFERENCES doctors(doctor_id),
            FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
        )
        """)

        cur.execute("CREATE INDEX IF NOT EXISTS idx_phone ON customers(phone)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_booking ON bookings(doctor_id,appointment_date)")

        doctors = [
            ("D1", "Dr. Rohit Sharma", "General Physician", "10:00-14:00"),
            ("D2", "Dr. Pranjal Verma", "Dermatologist", "11:00-16:00"),
            ("D3", "Dr. Deepak Gaund", "Orthopedic", "09:00-13:00"),
            ("D4", "Dr. Kaun Rao", "Pediatrician", "10:00-15:00"),
            ("D5", "Dr. Sreyas Iyer", "ENT Specialist", "12:00-17:00"),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO doctors VALUES (?,?,?,?)",
            doctors
        )

def get_all_doctors():
    with get_connection() as conn:
        return conn.execute("SELECT * FROM doctors").fetchall()

def get_doctor_by_speciality(speciality):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM doctors WHERE speciality LIKE ?",
            (f"%{speciality.strip()}%",)
        ).fetchall()

def get_doctor_by_id(doctor_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM doctors WHERE doctor_id=?",
            (doctor_id,)
        ).fetchone()

def get_customer_by_phone(phone):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM customers WHERE phone=?",
            (phone,)
        ).fetchone()

def create_customer(name, phone):
    customer = get_customer_by_phone(phone)
    if customer:
        return customer[0]
    customer_id = str(uuid.uuid4())
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO customers VALUES (?,?,?)",
            (customer_id, name, phone)
        )
    return customer_id

def create_booking(doctor_id, customer_id, date, time):
    with get_connection() as conn:

        exists = conn.execute("""
        SELECT 1 FROM bookings
        WHERE doctor_id=?
        AND appointment_date=?
        AND appointment_time=?
        AND UPPER(status)='CONFIRMED'
        """, (doctor_id, date, time)).fetchone()

        if exists:
            raise ValueError("This slot is already booked.")

        booking_id = str(uuid.uuid4())

        conn.execute("""
        INSERT INTO bookings
        VALUES (?,?,?,?,?,?)
        """, (
            booking_id,
            doctor_id,
            customer_id,
            date,
            time,
            "CONFIRMED"
        ))

    return booking_id
def get_bookings_by_customer(customer_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM bookings WHERE customer_id=?",
            (customer_id,)
        ).fetchall()

def get_bookings_by_doctor_and_date(doctor_id, date):
    with get_connection() as conn:
        rows = conn.execute("""
        SELECT appointment_time
        FROM bookings
        WHERE doctor_id=?
        AND appointment_date=?
        AND UPPER(status)='CONFIRMED'
        """, (doctor_id, date)).fetchall()

    return [normalize_time(r[0]) for r in rows]

def get_booking_by_id(booking_id):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM bookings WHERE booking_id=?",
            (booking_id,)
        ).fetchone()

def save_new_booking(booking_data):
    with get_connection() as conn:
        cur = conn.cursor()

        phone = booking_data["patient_phone"]
        name = booking_data["patient_name"]

        customer = cur.execute(
            "SELECT customer_id FROM customers WHERE phone=?",
            (phone,)
        ).fetchone()

        if customer:
            customer_id = customer[0]
        else:
            customer_id = str(uuid.uuid4())
            cur.execute(
                "INSERT INTO customers VALUES (?,?,?)",
                (customer_id, name, phone)
            )

        doctor = cur.execute(
            "SELECT doctor_id FROM doctors WHERE LOWER(doctor_name)=LOWER(?)",
            (booking_data["doctor_name"],)
        ).fetchone()

        if not doctor:
            raise ValueError("Doctor not found.")

        doctor_id = doctor[0]

        slot = cur.execute("""
        SELECT 1 FROM bookings
        WHERE doctor_id=?
        AND appointment_date=?
        AND appointment_time=?
        AND UPPER(status)='CONFIRMED'
        """, (
            doctor_id,
            booking_data["appointment_date"],
            booking_data["time_slot"]
        )).fetchone()

        if slot:
            raise ValueError("Selected slot already booked.")

        cur.execute("""
        INSERT INTO bookings
        VALUES (?,?,?,?,?,?)
        """, (
            booking_data["booking_id"],
            doctor_id,
            customer_id,
            booking_data["appointment_date"],
            booking_data["time_slot"],
            booking_data.get("status", "CONFIRMED")
        ))

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("Done.")


def normalize_time(value):
    """Read both legacy chat values and 24-hour service values."""
    from datetime import datetime
    if value.upper().endswith(("AM", "PM")):
        return datetime.strptime(value, "%I:%M %p").strftime("%H:%M")
    return value
