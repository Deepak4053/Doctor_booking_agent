import streamlit as st
import uuid
# Adjust imports based on your actual file structure
from agents.booking_agent import process_message
from data.db import init_db

def initialize_session():
    if "state" not in st.session_state:
        # Define the initial empty state to match your BookingState typedict
        st.session_state.state = {
            "messages": [],
            "stage": "greeting",
            "available_options": [],
            "selected_speciality": "",
            "selected_doctor": "",
            "selected_date": "",
            "selected_slot": "",
            "customer_name": "",
            "customer_phone": "",
            "booking_id": ""
        }
    if "initialized" not in st.session_state:
        st.session_state.initialized = False
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())

def handle_user_input(user_input: str):
    """Callback function to handle user input and update state."""
    st.session_state.state = process_message(
        st.session_state.state,
        user_input,
        thread_id=st.session_state.session_id
    )

def display_chat_history():
    """Display the chat history with persistent options and styling."""
    messages = st.session_state.state.get("messages", [])

    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    current_stage = st.session_state.state.get("stage")
    options = st.session_state.state.get("available_options", [])
    if options and current_stage not in ["completed", "cancelled"]:
        st.markdown("---")

        cols = st.columns(min(len(options), 3))
        for idx, option in enumerate(options):
            col_idx = idx % 3
            with cols[col_idx]:
                st.button(
                    option,
                    key=f"btn_active_{current_stage}_{idx}",
                    use_container_width=True,
                    on_click=handle_user_input,
                    args=(option,)
                )
def run_chat_ui():
    """Run the chat UI."""
    # Page config
    st.set_page_config(
        page_title="CarePlus Clinic - Book Appointment",
        page_icon="🏥",
        layout="centered"
    )

    # Custom CSS for distinction between messages
    st.markdown("""
        <style>
        [data-testid="stChatMessageUser"] {
            flex-direction: row-reverse;
            text-align: right;
            background-color: #e0f2f1;
            border-radius: 15px 15px 0px 15px;
        }
        [data-testid="stChatMessageAssistant"] {
            background-color: #f5f5f5;
            border-radius: 15px 15px 15px 0px;
        }
        </style>
    """, unsafe_allow_html=True)

    # Initialize database and session
    init_db()
    initialize_session()

    st.title("🏥 CarePlus Clinic")
    st.markdown("*Book your doctor appointment easily*")
    st.markdown("---")
    if not st.session_state.initialized:
        # Pass a hidden "hi" to trigger the greeting node immediately
        handle_user_input("Hi")
        st.session_state.initialized = True

    # Display chat history and dynamic buttons
    display_chat_history()
    current_stage = st.session_state.state.get("stage")
    if current_stage not in ["completed", "cancelled"]:
        prompt = st.chat_input("Type your message here...")
        if prompt:
            handle_user_input(prompt)
            st.rerun()  # Rerun is required here to clear the chat input box
    else:
        # Show restart button after completion
        st.markdown("---")
        if st.button("🔄 Start New Booking", use_container_width=True):
            st.session_state.state = {
                "messages": [], "stage": "greeting", "available_options": [],
                "selected_speciality": "", "selected_doctor": "", "selected_date": "",
                "selected_slot": "", "customer_name": "", "customer_phone": "", "booking_id": ""
            }
            st.session_state.initialized = False
            st.rerun()

if __name__ == "__main__":
    run_chat_ui()