import tempfile
import unittest
from unittest.mock import patch
from data import db
from services import appointments as visits


class ManagementTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", folder + "/clinic.db"))
        db.init_db()
        self.phone = "1234567890"
        self.customer = db.create_customer("Test Patient", self.phone)
        self.day, self.next = visits.days()
        self.ref = db.create_booking("D2", self.customer, self.day, "11:00")
        self.visit = visits.lookup(self.ref, self.phone)

    def change(self, target=None, approved=True):
        visits.change(
            self.ref, self.phone, self.visit, approved=approved, destination=target
        )

    def test_wrong_phone(self):
        with self.assertRaises(ValueError):
            visits.lookup(self.ref, "0000000000")

    def test_review_required(self):
        with self.assertRaises(ValueError):
            self.change(approved=False)
        self.assertEqual(visits.lookup(self.ref, self.phone), self.visit)

    def test_cancel_frees_slot(self):
        self.change()
        self.assertIsNone(db.get_booking_by_id(self.ref))
        self.assertTrue(db.create_booking("D2", self.customer, self.day, "11:00"))

    def test_move_preserves_reference_and_rejects_stale_review(self):
        self.change((self.next, "1:00 PM"))
        with self.assertRaises(ValueError):
            self.change()
        updated = visits.lookup(self.ref, self.phone)
        self.assertEqual((updated["day"], updated["time"]), (self.next, "13:00"))

    def test_conflict_preserves_original(self):
        db.create_booking("D2", self.customer, self.next, "1:00 PM")
        for target in [
            (self.next, "1:00 PM"),
            (self.day, "9:00 PM"),
            ("2099-01-01", "1:00 PM"),
        ]:
            with self.assertRaises(ValueError):
                self.change(target)
        self.assertEqual(visits.lookup(self.ref, self.phone), self.visit)
