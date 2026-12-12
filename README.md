# CarePlus · Appointment scheduling agent

A Streamlit demo by Deepak. One Gemini agent uses tools to search a clinic schedule. LangGraph tracks the booking steps. Python validates the choice and asks for approval before SQLite saves it.

## Run locally

From the repository root with Python 3.12, run the following commands.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1` for activation. The app creates a demo database with five doctors. It offers hourly slots for tomorrow and the day after using the server clock.

**Local mode** works immediately using known phrases and buttons. **Gemini mode** requires copying `.env.example` to `.env`, setting a private `GEMINI_API_KEY` and choosing a supported function-calling model in `GEMINI_MODEL`. Restart the app. The sidebar shows actual tool events and any fallback.

## Try a two-minute demo

1. Enter “Earliest dermatologist”. Expand Agent activity to see the availability check. With Gemini enabled, try “Find the first available skin appointment”.
2. Enter a fictional name and phone when prompted. Read the summary and select Yes. Save the booking ID.
3. Open Manage visit and enter the ID and phone. Pick another slot and review the move. Confirm it. The ID stays the same.
4. Look it up again. Review cancellation and select Keep appointment to demonstrate how the user can decline.
5. Run `python evaluate.py` to show the agent checking a second day after the first fills up. This uses a temporary database.

## Follow one booking through the code

```mermaid
flowchart LR
    Input[Chat turn] --> Interpret
    Interpret -->|Free text with API key| Gemini[Gemini and scheduling tools]
    Gemini --> Interpret
    Interpret --> Plan
    Plan -->|Doctor and search window known| Search
    Plan -->|Missing information| Ask[Wait for user]
    Search -->|Choices or approval needed| Ask
    Search -->|Approved and still available| Save
    Save -->|Conflict| Plan
    Save -->|Committed| Receipt
```

| File | Responsibility |
|---|---|
| ui/chat_ui.py | Chat, selection summary, tool trace and visit management |
| agents/booking_agent.py | Four graph nodes and their transitions |
| agents/llm_utils.py | Allowed tools, Gemini calls and six-round limit |
| agents/state.py | Fields remembered between chat turns |
| services/appointments.py | Shared availability, lookup, move and cancellation |
| data/db.py | SQLite tables, queries and booking writes |

See [the interview guide](INTERVIEW.md) for design decisions, a worked example and limitations. The older nodes, router and PNG diagrams belong to the earlier implementation. The diagram above describes the current booking flow.

## Verify the project

```bash
python -m unittest discover -v
python evaluate.py
python evaluate.py --live
```

The first command runs offline tests including simulated Gemini HTTP responses and a Streamlit booking, move and cancellation. The second checks four local scenarios. The optional third sends synthetic prompts to Google and may incur API charges. It checks the doctor, date, time and stage and rejects local fallback. Four scenarios are a smoke test, not a general accuracy estimate. GitHub Actions runs both offline commands.

## Demo boundaries

Use fictional data only. Free-text scheduling requests and selected appointment fields can go to Google. Enter contact details only at the dedicated prompts. Visit management stays local. The session holds chat history and up to eight turns of events. SQLite persists appointments and unencrypted customer records. Cancelling archives the slot separately and releases it for reuse.

The ID and phone check is a demo safeguard. A deployed clinic would need verified identity, access controls, protected storage, retention rules and privacy review. The sample schema associates one customer with each phone. The system handles scheduling only.
