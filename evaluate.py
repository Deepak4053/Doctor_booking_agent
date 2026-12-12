"""Synthetic scheduling checks. Pass --live to measure actual Gemini choices."""

import argparse
import os
import tempfile
from unittest.mock import patch

from agents.booking_agent import days, process_message
from agents.state import create_initial_state
from data import db


def evaluate(live):
    day, later = days()
    cases = [
        ("Earliest dermatologist", "collect_name", day, "11:00 AM"),
        ("Dr. Verma tomorrow at 1pm", "collect_name", day, "1:00 PM"),
        ("Dr. Verma tomorrow at 8pm", "select_slot", day, None),
        ("Earliest dermatologist", "collect_name", later, "11:00 AM"),
    ]
    passed = 0
    for i, (message, stage, expected_day, slot) in enumerate(cases):
        if i == 3:
            patient = db.create_customer("Demo Patient", "1234567890")
            for hour in range(11, 16):
                db.create_booking("D2", patient, day, f"{hour}:00")
            print("Simulated a full first day.")
        result = process_message(create_initial_state(), message)
        trace = result["trace"]
        correct = (
            result["stage"],
            result["selected_date"],
            result["selected_slot"],
            result["selected_doctor"],
        ) == (stage, expected_day, slot, "Dr. Pranjal Verma")
        if live:
            correct &= "Tool • propose_booking" in trace and not any(
                "fallback" in e for e in trace
            )
        print("PASS" if correct else "FAIL", message, "\n ", " → ".join(trace))
        passed += correct
    print(
        "Gemini" if live else "Local rules", f"{passed}/{len(cases)} scenarios passed"
    )
    return passed == len(cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="Send synthetic requests to Gemini. API charges may apply.",
    )
    live = parser.parse_args().live
    if live and not os.getenv("GEMINI_API_KEY"):
        parser.error("Set GEMINI_API_KEY to run live evaluation.")
    if not live:
        os.environ.pop("GEMINI_API_KEY", None)
    with (
        tempfile.TemporaryDirectory() as folder,
        patch.object(db, "DB_PATH", folder + "/demo.db"),
    ):
        db.init_db()
        raise SystemExit(0 if evaluate(live) else 1)
