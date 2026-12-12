# 🏥 AI Agent for Medical Appointment Booking

An AI-powered medical appointment booking system built using **Python, LangGraph, and SQLite**. The chatbot helps users find doctors and book appointments through a conversational interface.

## How the booking agent works

Try “Earliest dermatologist” to search tomorrow and the day after in order,
or “Dr. Verma tomorrow at 1 PM” to request one time. Dates use the server's
local calendar. You can also enter a displayed ISO date. Change a preference
before confirming by typing “day after tomorrow” or “2 PM”. Use “start over”
to clear selections or “cancel” to discard a pending request. Existing
appointments cannot be cancelled through chat.

## Gemini tool calling

Use Python 3.11+ and install requirements below. Copy `.env.example` to
`.env` in the project root and set `GEMINI_API_KEY` to a fresh Google AI Studio
key. Set `GEMINI_MODEL` to a function-calling model available to your account.
Restart Streamlit after changes. Without a key, scheduling uses local rules.

Try “Find the latest available skin appointment tomorrow”. On free-text
scheduling turns, LangGraph calls Gemini with the current request, selected
appointment fields and two dates. Gemini can list doctors, compare live
openings, propose a booking, display choices or discard the draft. Tool
results go back to Gemini for up to six model requests per turn. The app
validates proposals and handles unavailable models with local rules.

Buttons, name and phone collection, and final approval stay local. Use
“start over” to change plans during contact collection. Only an explicit
Yes or Confirm following review can trigger a database write. The app
checks availability again before saving. Streamlit holds conversation state.
Use synthetic data for demos. Free text can include sensitive information
and is sent to Google during scheduling. Chat history and SQLite may contain
contact details. Review data processing requirements before real patient use.

Run `python -m unittest discover -v` for isolated tests with simulated Gemini
HTTP responses.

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