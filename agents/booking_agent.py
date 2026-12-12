"""Run one bounded planning loop per chat turn. Session state belongs to the UI."""

import re
import sqlite3
import uuid
from services.appointments import available, days

from langgraph.graph import END, StateGraph

from agents import llm_utils
from agents.state import BookingState, create_initial_state
from data import db
from services.doctor_service import parse_time_slot


def reply(state, stage, message, options=()):
    state.update(
        stage=stage, available_options=list(options), action="stop", approved=False
    )
    state["trace"].append("Result • " + stage.replace("_", " "))
    state["messages"].append(
        {"role": "assistant", "content": state.pop("notice", "") + message}
    )
    state["notice"] = ""
    return state


def interpret(state: BookingState):
    raw = state["messages"][-1]["content"].strip()
    text = raw.casefold()
    stage = state["stage"]
    state.update(approved=False, action="plan", notice="")
    if text in {"cancel", "cancel booking", "stop", "quit"} or (
        stage == "confirm" and text in {"no", "n"}
    ):
        return reply(
            state, "cancelled", "Booking request discarded. No appointment was made."
        )
    if text in {"hi", "hello", "hey", "start over"}:
        if text == "start over":
            state.update(
                create_initial_state(), messages=state["messages"], earliest=False
            )
        if state["stage"] == "greeting":
            return reply(
                state,
                "greeting",
                "Welcome! Try “Earliest dermatologist tomorrow” or choose below.",
                ["Book Appointment", "Cancel"],
            )
        return state
    if stage == "confirm" and text in {"yes", "confirm"}:
        state["trace"].append("Patient approved • recheck before saving")
        state["approved"] = True
        return state

    # Names can also be doctor surnames. Handle contact fields before scheduling.
    if stage == "collect_name":
        if not re.fullmatch(r"[^\W\d_]+(?:[ .'’-]+[^\W\d_]+)*", raw) or text in {
            "yes",
            "no",
            "confirm",
        }:
            return reply(state, stage, "Please enter the patient's name.")
        state["customer_name"] = raw
    elif stage == "collect_phone":
        if not re.fullmatch(r"\+?\d{7,15}", raw):
            return reply(state, stage, "Enter 7–15 digits, optionally starting with +.")
        state["customer_phone"] = raw
    if stage in {"collect_name", "collect_phone"}:
        state["trace"].append("Contact field validated locally")
        return state
    local = raw in state["available_options"]
    if llm_utils.configured() and not local:
        state["trace"].append("Gemini • request scheduling tools")
        choice = llm_utils.choose(state, days())
        if choice is None:
            state["trace"].append("Gemini unavailable • local fallback")
            state["notice"] = "Gemini unavailable. Using local booking rules. "
        elif choice.get("discard"):
            return reply(state, "cancelled", "Pending request discarded.")
        elif choice.get("menu"):
            state.update(
                selected_speciality=None,
                selected_doctor=None,
                selected_slot=None,
                selected_date=None,
                earliest=False,
            )
            return state
        else:
            state.update(choice)
            return state

    state["trace"].append("Local input handling")
    doctors = db.get_all_doctors()
    matches = [
        d
        for d in doctors
        if any(
            re.search(r"\b" + re.escape(term.casefold()) + r"\b", text)
            for term in (d[1].removeprefix("Dr. "), d[1].split()[-1], d[2])
        )
    ]
    tomorrow, later = days()
    day = later if "day after" in text else tomorrow if "tomorrow" in text else None
    explicit = re.search(r"\b\d{4}-\d{2}-\d{2}\b", text)
    if explicit:
        day = explicit[0]
    if day and day not in days():
        return reply(
            state, "select_date", "Choose a date within our booking window.", days()
        )
    time = re.search(r"(?<!:)\b(0?[1-9]|1[0-2])(?::(\d\d))?\s*([ap]m)\b", text)
    earliest = bool(re.search(r"\b(earliest|first available|asap)\b", text))
    if matches:
        specialties = {d[2] for d in matches}
        if len(specialties) > 1:
            return reply(
                state, "select_speciality", "Which specialty?", sorted(specialties)
            )
        specialty = matches[0][2]
        doctor = matches[0][1] if len(matches) == 1 else None
        if (
            doctor != state["selected_doctor"]
            or specialty != state["selected_speciality"]
        ):
            state.update(
                selected_speciality=specialty,
                selected_doctor=doctor,
                selected_slot=None,
            )
    if day and day != state["selected_date"]:
        state.update(selected_date=day, selected_slot=None)
    if time:
        state.update(
            selected_slot=f"{int(time[1])}:{time[2] or '00'} {time[3].upper()}",
            earliest=False,
        )
    elif earliest:
        state.update(selected_slot=None, earliest=True)
    elif not (matches or day):
        if text != "book appointment":
            state["notice"] += "Please check the details below. "
    return state


def plan(state: BookingState):
    doctors = db.get_all_doctors()
    if not state["selected_speciality"]:
        return reply(
            state,
            "select_speciality",
            "Which specialty?",
            sorted({d[2] for d in doctors}),
        )
    if not state["selected_doctor"]:
        return reply(
            state,
            "select_doctor",
            "Which doctor?",
            [d[1] for d in doctors if d[2] == state["selected_speciality"]],
        )
    if state["selected_date"] not in days():
        state["selected_date"] = None
        if not state.get("earliest") or state["approved"]:
            return reply(state, "select_date", "Which date?", days())
    state["action"] = "search"
    return state


def search(state: BookingState):
    doctor = next(
        (d for d in db.get_all_doctors() if d[1] == state["selected_doctor"]), None
    )
    if not doctor:
        state.update(
            selected_doctor=None,
            selected_speciality=None,
            selected_slot=None,
            action="plan",
        )
        return state
    dates = [state["selected_date"]] if state["selected_date"] else days()
    for day in dates:
        slots = available(doctor[0], doctor[3], day)
        state["trace"].append(f"Checked {doctor[1]} on {day} • {len(slots)} openings")
        if slots:
            break
    if not slots:
        state.update(selected_slot=None, selected_date=None, earliest=False)
        alternatives = [d for d in days() if d not in dates]
        return reply(
            state,
            "select_date",
            "No openings on the requested dates. Try another date or doctor.",
            alternatives or ["Start over"],
        )
    state["selected_date"] = day
    if state.get("earliest"):
        state.update(selected_slot=slots[0], earliest=False)
    summary = f"{doctor[1]} on {day}"
    if state["selected_slot"] not in slots:
        warning = "That time is unavailable. " if state["selected_slot"] else ""
        state["selected_slot"] = None
        return reply(
            state, "select_slot", warning + f"Available times for {summary}", slots
        )
    summary += f" at {state['selected_slot']}"
    if not state["customer_name"]:
        return reply(state, "collect_name", summary + ". What is the patient's name?")
    if not state["customer_phone"]:
        return reply(state, "collect_phone", summary + ". What is the contact number?")
    if not state["approved"]:
        return reply(
            state,
            "confirm",
            f"Book {summary} for {state['customer_name']} "
            f"(phone ending {state['customer_phone'][-4:]})?",
            ["Yes", "No"],
        )
    state["action"] = "save"
    return state


def save(state: BookingState):
    booking_id = str(uuid.uuid4())
    try:
        db.save_new_booking(
            dict(
                booking_id=booking_id,
                doctor_name=state["selected_doctor"],
                appointment_date=state["selected_date"],
                time_slot=parse_time_slot(state["selected_slot"]),
                patient_name=state["customer_name"],
                patient_phone=state["customer_phone"],
            )
        )
    except (ValueError, sqlite3.IntegrityError):
        state.update(
            approved=False,
            selected_slot=None,
            action="plan",
            notice="Could not reserve that time. ",
        )
        return state
    state["trace"].append("SQLite • booking committed")
    state["booking_id"] = booking_id
    return reply(
        state,
        "completed",
        f"Booking confirmed with {state['selected_doctor']} on "
        f"{state['selected_date']} at {state['selected_slot']}. Booking ID {booking_id}",
    )


def build_booking_graph():
    graph = StateGraph(BookingState)
    for node in (interpret, plan, search, save):
        graph.add_node(node)
    graph.set_entry_point("interpret")
    for node, routes in {
        "interpret": ["plan"],
        "plan": ["search"],
        "search": ["plan", "save"],
        "save": ["plan"],
    }.items():
        graph.add_conditional_edges(
            node, lambda s: s["action"], {**{r: r for r in routes}, "stop": END}
        )
    return graph.compile()


booking_graph = build_booking_graph()


def process_message(state, user_message, thread_id="default"):
    if state["stage"] in {"completed", "cancelled"}:
        return state
    turn = {
        **state,
        "trace": [],
        "messages": [*state["messages"], {"role": "user", "content": user_message}],
    }
    try:
        result = booking_graph.invoke(turn)
    except sqlite3.Error:
        result = reply(
            turn,
            state["stage"],
            "Database unavailable. Please retry.",
            state["available_options"],
        )
    result["trace_history"] = [*state.get("trace_history", []), result["trace"]][-8:]
    return result
