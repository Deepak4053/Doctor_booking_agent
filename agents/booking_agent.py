import re
import difflib
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from agents.state import BookingState
from agents.nodes import (
    greeting_node,
    select_speciality_node,
    select_doctor_node,
    select_date_node,
    select_slot_node,
    confirm_node,
    collect_name_node,  # Renamed for clarity
    collect_phone_node,  # NEW NODE
    completed_node,
    cancelled_node,
)
from agents.router import llm_router
def build_booking_graph():
    workflow = StateGraph(BookingState)

    # Nodes
    workflow.add_node("greeting", greeting_node)
    workflow.add_node("select_speciality", select_speciality_node)
    workflow.add_node("select_doctor", select_doctor_node)
    workflow.add_node("select_date", select_date_node)
    workflow.add_node("select_slot", select_slot_node)
    workflow.add_node("confirm", confirm_node)
    workflow.add_node("collect_name", collect_name_node)
    workflow.add_node("collect_phone", collect_phone_node)  # NEW
    workflow.add_node("completed", completed_node)
    workflow.add_node("cancelled", cancelled_node)

    workflow.set_entry_point("greeting")
    # Routing
    workflow.add_conditional_edges(
        "greeting",
        llm_router,
        {
            "select_speciality": "select_speciality",
            "cancelled": "cancelled"
        }
    )

    # Flow
    workflow.add_edge("select_speciality", "select_doctor")
    workflow.add_edge("select_doctor", "select_date")
    workflow.add_edge("select_date", "select_slot")
    workflow.add_edge("select_slot", "confirm")

    # Updated Collection Flow
    workflow.add_edge("confirm", "collect_name")
    workflow.add_edge("collect_name", "collect_phone")
    workflow.add_edge("collect_phone", "completed")
    workflow.add_edge("completed", END)
    workflow.add_edge("cancelled", END)
    return workflow.compile(checkpointer=MemorySaver())


booking_graph = build_booking_graph()
def flexible_match(user_input, options):
    if not options:
        return user_input

    time_pattern = r'(\d{1,2})(?::?00)?\s*(AM|PM|am|pm)'
    match = re.search(time_pattern, user_input.strip())
    if match:
        hour = match.group(1)
        period = match.group(2).upper()
        normalized_time = f"{hour}:00 {period}"
        if normalized_time in options:
            return normalized_time

    # 2. Fuzzy string matching for typos
    matches = difflib.get_close_matches(
        user_input.lower(),
        [opt.lower() for opt in options],
        n=1,
        cutoff=0.6
    )

    if matches:
        for opt in options:
            if opt.lower() == matches[0]:
                return opt

    # 3. Check for yes/no variations
    if user_input.lower() in ["y", "yea", "yes", "yup", "sure", "ok"] and "Yes" in options:
        return "Yes"
    if user_input.lower() in ["n", "no", "nope", "nah"] and "No" in options:
        return "No"

    return None


def process_message(state, user_message, thread_id="default"):
    # Save user input
    state["messages"].append({
        "role": "user",
        "content": user_message
    })

    # ✅ SMART Validation & Normalization
    if state.get("available_options"):
        matched_option = flexible_match(user_message, state["available_options"])

        if not matched_option:
            state["messages"].append({
                "role": "assistant",
                "content": f"⚠️ Please select a valid option from: {', '.join(state['available_options'])}"
            })
            return state
        else:
            user_message = matched_option  # Overwrite with clean input

    stage = state.get("stage", "greeting")

    # 🔥 OPTIMIZED FLOW CONTROL
    if stage == "greeting":
        if "book" in user_message.lower():
            return select_speciality_node(state)
        elif "cancel" in user_message.lower():
            return cancelled_node(state)
        else:
            return greeting_node(state)

    elif stage == "select_speciality":
        state["selected_speciality"] = user_message
        return select_doctor_node(state)

    elif stage == "select_doctor":
        state["selected_doctor"] = user_message
        return select_date_node(state)

    elif stage == "select_date":
        # Extract just the date part if using the dynamic dates
        state["selected_date"] = user_message.split("(")[1].replace(")",
                                                                    "").strip() if "(" in user_message else user_message
        return select_slot_node(state)

    elif stage == "select_slot":
        state["selected_slot"] = user_message
        return confirm_node(state)

    elif stage == "confirm":
        if user_message == "Yes":
            return collect_name_node(state)
        else:
            return cancelled_node(state)

    elif stage == "collect_name":
        state["customer_name"] = user_message.strip().title()  # Format name properly
        return collect_phone_node(state)

    elif stage == "collect_phone":
        state["customer_phone"] = user_message.strip()
        return completed_node(state)

    return state