# How to explain CarePlus

## A 30-second introduction

“I built a scheduling agent that can search a doctor's calendar, compare openings and propose a visit. Gemini decides which scheduling tools to call. LangGraph tracks what information is missing. The app checks the slot again after approval and only shows a receipt after the database accepts the booking. I can also demonstrate how the system handles a full schedule or a failed model call.”

## Walk through one example

Run `python evaluate.py` and point to the final scenario. It runs locally, so you can explain it without internet access.

- **Goal** — Find the earliest dermatologist visit.
- **Observation** — The first date has zero openings. The demo deliberately fills all five slots.
- **Decision** — The request allows either date, so search the second date. If the user specified only tomorrow, ask before changing dates.
- **Result** — The second day has five openings. Offer 11 AM and request the patient's name. No booking exists yet for this request.

In local mode this is a Python loop. With Gemini enabled, the model can call `list_doctors`, call `check_availability` for each day and use `propose_booking`. Each result goes back to the model until it returns a selection or reaches the limit. Run `python evaluate.py --live` to see what the configured model actually did.

## Questions to practice

**Where is the intelligence?** Gemini interprets scheduling language and selects tools based on observations. Python enforces the dates, valid slots and approval. The sidebar records observable actions, without exposing private model reasoning or patient fields.

**What does LangGraph add?** Each node has one job. Interpret reads the turn, plan finds missing information, search checks openings and save commits the booking. A conflict can send the graph back to plan. Waiting for a person ends the current graph invocation. Streamlit supplies the state on the next turn.

**Why one agent?** The tools share a single scheduling goal. One state object makes failures easy to reproduce. Existing appointment changes use forms because the user needs to verify the exact record and action.

**What if two people choose the same slot?** Availability is a snapshot. The app checks again after confirmation. A unique database constraint protects the final write. For a move, the service takes a write lock, compares the current visit with the reviewed version and updates it in one transaction. A failed move preserves the original.

**How do you test an unpredictable model?** Simulate model responses to test tool execution and forbidden writes. Use live prompts separately to test the model's decisions. Report which mode ran and the number of cases. Never describe the local pass count as Gemini accuracy.

**What would you improve next?** Add verified user accounts before working with real data. Expand the evaluation set with ambiguous dates, time ranges and corrections. Compare model versions using the same prompts and database fixtures.
