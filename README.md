# 🏥 AI Agent for Medical Appointment Booking

An AI-powered medical appointment booking system built using **Python, LangGraph, and SQLite**. The chatbot helps users find doctors and book appointments through a conversational interface.

## ✨ Features
- 👨‍⚕️ Search doctors by specialization
- 📅 Book appointments
- 👤 Store patient details
- 🚫 Prevent duplicate bookings
- 💾 SQLite database
- 🤖 LangGraph-based AI workflow

## 📁 Project Structure
```
Ai_agent_forMedical/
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
cd Ai_agent_forMedical

python -m venv .venv
.venv\Scripts\activate    # Windows

pip install -r requirements.txt
```

## ▶️ Run the Project

Initialize the database:

```bash
python data/db.py
```
Start the application:

```bash
python app.py
```
## 🛠️ Tech Stack
- Python
- LangGraph
- LangChain
- SQLite
## 👨‍💻 Author
**Deepak**