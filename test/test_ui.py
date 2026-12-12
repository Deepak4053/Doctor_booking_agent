import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from data import db
from services.appointments import lookup, days


class DemoTest(unittest.TestCase):
    def test_booking_move_cancel(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", folder + "/clinic.db"))
        self.enterContext(patch.dict("os.environ", {"GEMINI_API_KEY": ""}))
        app = AppTest.from_file("../app.py", default_timeout=10).run()

        def click(label):
            next(b for b in app.button if b.label == label).click().run()
            self.assertFalse(app.exception)

        phone = "1234567890"
        for text in ("Earliest dermatologist", "Test Patient", phone):
            app.chat_input[0].set_value(text).run()
        click("Yes")
        ref = app.session_state.state["booking_id"]
        app.radio[0].set_value("Manage visit").run()

        def find():
            app.text_input[0].set_value(ref)
            app.text_input[1].set_value(phone)
            click("Find appointment")

        find()
        app.selectbox[0].set_value(days()[1]).run()
        click("Review reschedule")
        click("Confirm change")
        self.assertEqual(lookup(ref, phone)["day"], days()[1])
        app.run()
        find()
        click("Review cancellation")
        click("Confirm change")
        self.assertIsNone(db.get_booking_by_id(ref))
