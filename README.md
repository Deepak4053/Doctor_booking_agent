# 🏥 AI Agent for Medical Appointment Booking

An AI-powered medical appointment booking system built using **Python, LangGraph, and SQLite**. The chatbot helps users find doctors and book appointments through a conversational interface.

## How the booking agent works

Try “Earliest dermatologist” to search tomorrow and the day after in order,
or “Dr. Verma tomorrow at 1 PM” to request one time. Dates use the server's
local calendar. You can also enter a displayed ISO date. Change a preference
before confirming by typing “day after tomorrow” or “2 PM”. Use “start over”
to clear selections or “cancel” to discard a pending request. Existing
appointments cannot be cancelled through chat.

Each turn runs the LangGraph in `agents/booking_agent.py`. It interprets
known phrases locally, chooses the next missing detail, searches SQLite,
and rechecks availability on explicit Yes or Confirm. A conflict returns
to planning. Streamlit holds conversation state. No model key is required.
The older router, nodes, and LLM helper are outside this execution path.
Use synthetic data for testing. Chat history contains contact details.

Run `python -m unittest discover -v` for isolated booking tests.

## ✨ Features
- 👨‍⚕️ Search doctors by specialization
- 📅 Book appointments
- 👤 Store patient details
- 🚫 Prevent duplicate bookings
- 💾 SQLite database
- 🤖 LangGraph-based AI workflow

## 📁 Project Structure
```
Doctor_booking_agent/
│── agents/
│── data/
│── services/
│── ui/
│── clinic.db
│── app.py
│── requirements.txt
└── README.md
```

## 🚀 Installation

```bash
git clone https://github.com/Deepak4053/Doctor_booking_agent
cd Doctor_booking_agent

python -m venv .venv
source .venv/bin/activate  # Windows uses .venv\Scripts\activate

pip install -r requirements.txt
```

## ▶️ Run the Project

Initialize the database:

```bash
python data/db.py
```
Start the application:

```bash
streamlit run app.py
```
## 🛠️ Tech Stack
- Python
- LangGraph
- LangChain
- SQLite
## 👨‍💻 Author
**Deepak**