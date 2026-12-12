if __name__ == "__main__":
    from data.db import init_db
    init_db()
    from agents.booking_agent import process_message
    from agents.state import create_initial_state


    state = create_initial_state()

    print("🤖 AI Clinic Assistant (type 'exit' to quit)\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() in ["exit", "quit"]:
            print("👋 Goodbye!")
            break

        state = process_message(state, user_input)

        last_msg = state["messages"][-1]["content"]
        print("Bot:", last_msg)

        if state.get("available_options"):
            print("Options:", ", ".join(state["available_options"]))