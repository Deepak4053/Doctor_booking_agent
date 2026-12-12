import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from agents.booking_agent import days, process_message
from agents.state import create_initial_state
from data import db


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict("os.environ", {"GEMINI_API_KEY": ""}))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = patch.object(db, "DB_PATH", directory.name + "/test.db")
        path.start()
        self.addCleanup(path.stop)
        db.init_db()
        self.state = create_initial_state()

    def say(self, *messages):
        for msg in messages:
            self.state = process_message(self.state, msg)
        return self.state["stage"]

    def prepare(self):
        self.assertEqual(
            self.say("Dr. Verma tomorrow at 1pm", "Jane Doe", "9876543210"), "confirm"
        )

    def test_confirmation(self):
        self.prepare()
        self.assertEqual(self.say("yesterday"), "confirm")
        self.assertFalse(db.get_customer_by_phone("9876543210"))
        self.assertEqual(self.say("Yes"), "completed")
        self.say("Yes")
        self.assertEqual(db.get_bookings_by_doctor_and_date("D2", days()[0]), ["13:00"])

    def test_conflict(self):
        self.prepare()
        customer = db.create_customer("Another", "1234567890")
        db.create_booking("D2", customer, days()[0], "1:00 PM")
        self.assertEqual(self.say("Yes"), "select_slot")
        self.assertNotIn("1:00 PM", self.state["available_options"])
        self.assertEqual(self.say("2pm"), "confirm")

    def test_earliest(self):
        customer = db.create_customer("Another", "1234567890")
        for hour in range(11, 16):
            db.create_booking("D2", customer, days()[0], f"{hour}:00")
        self.assertEqual(self.say("earliest dermatologist"), "collect_name")
        self.assertEqual(self.state["selected_date"], days()[1])
        self.assertEqual(self.state["selected_slot"], "11:00 AM")

    def test_change_and_cancel(self):
        self.prepare()
        self.assertEqual(
            self.say("instead Dr. Sharma day after tomorrow"), "select_slot"
        )
        self.assertEqual(self.say("11am"), "confirm")
        self.assertEqual(self.say("cancel"), "cancelled")
        self.assertFalse(db.get_customer_by_phone("9876543210"))

    def test_failure(self):
        self.prepare()
        with patch.object(
            db, "save_new_booking", side_effect=sqlite3.OperationalError()
        ):
            self.assertEqual(self.say("Yes"), "confirm")
            self.assertIsNone(self.state["booking_id"])

    def test_buttons_and_validation(self):
        self.say(
            "Hi", "Book Appointment", "Dermatologist", days()[0], "11:00 AM", "Ann"
        )
        self.assertEqual(self.say("123"), "collect_phone")
        self.assertEqual(self.say("start over"), "greeting")
        self.assertIsNone(self.state["customer_name"])

    def test_patient_can_share_doctor_surname(self):
        self.assertEqual(
            self.say("earliest dermatologist", "Jane Sharma"), "collect_phone"
        )
        self.assertEqual(self.state["selected_doctor"], "Dr. Pranjal Verma")
        self.assertNotIn("Jane Sharma", str(self.state["trace_history"]))
