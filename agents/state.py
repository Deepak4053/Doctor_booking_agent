from typing import TypedDict, List, Optional
from typing_extensions import NotRequired


class BookingState(TypedDict):
    """State for the booking conversation."""

    messages: List[dict]  # Chat history
    stage: str  # greeting, select_speciality, select_doctor, etc.
    selected_speciality: Optional[str]  # Chosen medical specialty
    selected_doctor: Optional[str]  # Selected doctor details
    selected_date: Optional[str]  # Appointment date
    selected_slot: Optional[str]  # Time slot
    customer_name: Optional[str]  # Customer name
    customer_phone: Optional[str]  # Customer phone
    booking_id: Optional[str]  # Confirmation ID
    available_options: List[str]  # UI options
    earliest: NotRequired[bool]
    approved: NotRequired[bool]
    action: NotRequired[str]
    trace: NotRequired[list[str]]
    trace_history: NotRequired[list[list[str]]]
    notice: NotRequired[str]


def create_initial_state() -> BookingState:
    """Create initial state for the conversation."""
    return {
        "messages": [],
        "stage": "greeting",
        "selected_speciality": None,
        "selected_doctor": None,
        "selected_date": None,
        "selected_slot": None,
        "customer_name": None,
        "customer_phone": None,
        "booking_id": None,
        "available_options": [],
    }
