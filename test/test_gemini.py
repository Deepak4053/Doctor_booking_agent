import json
import tempfile
import unittest
from unittest.mock import patch

import httpx
from agents.booking_agent import days, process_message
from agents.state import create_initial_state
from data import db


class GeminiTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(db, "DB_PATH", folder + "/clinic.db"))
        self.enterContext(patch.dict("os.environ", {"GEMINI_API_KEY": "test-only"}))
        db.init_db()
        self.state = create_initial_state()

    def say(self, msg):
        self.state = process_message(self.state, msg)
        return self.state["stage"]

    def test_native_calls(self):
        day = days()[0]
        args = {"doctor_id": "D2", "day": day}
        calls = iter(
            [
                ("list_doctors", {}),
                ("check_availability", args),
                ("propose_booking", dict(args, slot="1:00 PM")),
            ]
        )

        def send(client, request, **kwargs):
            name, params = next(calls)
            self.assertIn(b"functionDeclarations", request.content)
            if name == "propose_booking":
                self.assertIn(b"functionResponse", request.content)
                self.assertEqual(json.loads(request.content)["contents"][-1]["role"], "user")
                self.assertIn(b"1:00 PM", request.content)
            part = {"functionCall": {"name": name, "args": params}}
            return httpx.Response(
                200,
                request=request,
                json={
                    "candidates": [
                        {
                            "content": {"role": "model", "parts": [part]},
                            "finishReason": "STOP",
                        }
                    ]
                },
            )

        with patch.object(httpx.Client, "send", send):
            self.assertEqual(
                self.say("Skin appointment after lunch please"), "collect_name"
            )
            self.assertEqual(self.say("Jane Doe"), "collect_phone")
            self.assertEqual(self.say("1234567890"), "confirm")
            self.assertFalse(db.get_customer_by_phone("1234567890"))
            self.assertEqual(self.say("Yes"), "completed")

    def test_offline_fallback(self):
        with patch("httpx.Client.send", side_effect=httpx.ConnectError("offline")):
            self.assertEqual(self.say("Book dermatologist tomorrow"), "select_slot")
            self.assertIn("Gemini unavailable", self.state["messages"][-1]["content"])

    def test_model_cannot_write(self):
        def send(client, request, **kwargs):
            part = {"functionCall": {"name": "save_new_booking", "args": {}}}
            return httpx.Response(
                200,
                request=request,
                json={
                    "candidates": [
                        {
                            "content": {"role": "model", "parts": [part]},
                            "finishReason": "STOP",
                        }
                    ]
                },
            )

        with patch.object(httpx.Client, "send", send):
            self.say("book now")
            self.assertIn("Gemini unavailable", self.state["messages"][-1]["content"])
            with db.get_connection() as conn:
                self.assertEqual(
                    conn.execute("SELECT count(*) FROM bookings").fetchone()[0], 0
                )
