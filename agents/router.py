def llm_router(state):
    # Get the latest message
    user_msg = state["messages"][-1]["content"].lower()

    if "cancel" in user_msg:
        return "cancelled"
    elif "book" in user_msg or "appointment" in user_msg:
        return "select_speciality"
    else:
        # If they type something unrecognized, keep them at the greeting node
        return "greeting"