import json
from datetime import datetime

from langchain_core.tools import tool

from app.database import SessionLocal
from app import crud, models
from app.agent.llm import get_reasoning_llm

EXTRACTION_PROMPT = """You are a pharmaceutical CRM data-extraction assistant.
Extract structured HCP interaction details from the field rep's free text below.
Return ONLY valid JSON (no markdown, no commentary) with exactly these keys:

{{
  "hcp_name_raw": string or null,
  "interaction_type": one of ["Meeting", "Call", "Virtual", "Conference"],
  "attendees": string or null,
  "topics_discussed": string or null,
  "materials_shared": [list of strings],
  "samples_distributed": [list of strings],
  "sentiment": one of ["Positive", "Neutral", "Negative"],
  "outcomes": string or null,
  "follow_up_actions": string or null
}}

Rules:
- Infer sentiment from tone/wording (e.g. "excited", "interested" -> Positive; "not interested", "declined" -> Negative; else Neutral).
- If a field isn't mentioned, use null (or empty list for list fields).
- Never invent facts that aren't implied by the text.

Field rep's note:
\"\"\"{text}\"\"\"
"""

SUMMARY_PROMPT = """Summarize the following field rep note into 2-4 concise bullet points
suitable for a CRM "Topics Discussed" field. Keep clinical/product details accurate.
Return plain text bullets only, no preamble.

Note:
\"\"\"{text}\"\"\"
"""

FOLLOWUP_PROMPT = """Based on this logged HCP interaction, suggest 2-4 concrete, short
follow-up actions a pharma field rep should take next (e.g. schedule follow-up meeting,
send a specific document, add to an advisory board list, share new trial data).
Return ONLY a JSON list of strings, no commentary.

Interaction details:
HCP: {hcp_name}
Type: {interaction_type}
Topics discussed: {topics}
Sentiment: {sentiment}
Outcomes: {outcomes}
"""


def _safe_json_parse(raw: str, fallback: dict):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    try:
        return json.loads(raw)
    except Exception:
        return fallback


# ---------------------------------------------------------------------------
# TOOL 1 (mandatory): log_interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(chat_text: str) -> str:
    """Log a new HCP interaction from a field rep's free-text/chat description.
    Uses an LLM to extract entities (HCP name, topics, sentiment, samples, outcomes)
    from the raw text, then saves a structured interaction record to the database.
    Use this when the rep describes a visit/call/meeting they just had, e.g.
    'Met Dr. Sharma today, discussed OncoBoost efficacy, she seemed positive, left a brochure'.
    """
    llm = get_reasoning_llm()
    prompt = EXTRACTION_PROMPT.format(text=chat_text)
    response = llm.invoke(prompt)
    extracted = _safe_json_parse(response.content, fallback={
        "hcp_name_raw": None,
        "interaction_type": "Meeting",
        "attendees": None,
        "topics_discussed": chat_text,
        "materials_shared": [],
        "samples_distributed": [],
        "sentiment": "Neutral",
        "outcomes": None,
        "follow_up_actions": None,
    })
    extracted["source"] = "chat"
    extracted["raw_chat_input"] = chat_text
    extracted["interaction_date"] = datetime.utcnow()

    db = SessionLocal()
    try:
        interaction = crud.create_interaction(db, extracted)
        return json.dumps({
            "status": "logged",
            "interaction_id": interaction.id,
            "hcp_name": interaction.hcp_name_raw,
            "sentiment": interaction.sentiment,
            "topics_discussed": interaction.topics_discussed,
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 2 (mandatory): edit_interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(interaction_id: str, updates_json: str) -> str:
    """Edit/modify a previously logged HCP interaction.
    `interaction_id` is the UUID of the interaction to update.
    `updates_json` is a JSON string of the fields to change, e.g.
    '{"sentiment": "Positive", "follow_up_actions": "Send Phase III data"}'.
    Only supplied fields are changed; everything else is left as-is.
    If interaction_id is unknown, pass the string 'latest' to edit the most recently logged interaction.
    """
    db = SessionLocal()
    try:
        if interaction_id == "latest":
            existing = crud.most_recent_interaction(db)
            if not existing:
                return json.dumps({"status": "error", "message": "No interactions logged yet."})
            interaction_id = existing.id

        patch = _safe_json_parse(updates_json, fallback={})
        updated = crud.update_interaction(db, interaction_id, patch)
        if not updated:
            return json.dumps({"status": "error", "message": f"No interaction found with id {interaction_id}"})
        return json.dumps({
            "status": "updated",
            "interaction_id": updated.id,
            "updated_fields": list(patch.keys()),
        })
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 3: summarize_notes (e.g. from a voice-transcribed note)
# ---------------------------------------------------------------------------
@tool
def summarize_notes(text: str) -> str:
    """Summarize a long free-text or voice-note transcript into concise bullet points
    suitable for the 'Topics Discussed' field. Use this when the rep pastes a long note
    or transcript and wants a cleaner summary rather than a full logged interaction.
    """
    llm = get_reasoning_llm()
    response = llm.invoke(SUMMARY_PROMPT.format(text=text))
    return response.content.strip()


# ---------------------------------------------------------------------------
# TOOL 4: suggest_followups
# ---------------------------------------------------------------------------
@tool
def suggest_followups(interaction_id: str) -> str:
    """Generate AI-suggested follow-up actions for a logged interaction (e.g. schedule
    a follow-up meeting, send specific literature, add HCP to an advisory board list).
    Pass 'latest' to use the most recently logged interaction. Saves the suggestions
    onto the interaction record and returns them as a JSON list.
    """
    db = SessionLocal()
    try:
        if interaction_id == "latest":
            interaction = crud.most_recent_interaction(db)
        else:
            interaction = crud.get_interaction(db, interaction_id)
        if not interaction:
            return json.dumps({"status": "error", "message": "Interaction not found."})

        llm = get_reasoning_llm()
        prompt = FOLLOWUP_PROMPT.format(
            hcp_name=interaction.hcp_name_raw or "Unknown",
            interaction_type=interaction.interaction_type,
            topics=interaction.topics_discussed or "N/A",
            sentiment=interaction.sentiment,
            outcomes=interaction.outcomes or "N/A",
        )
        response = llm.invoke(prompt)
        suggestions = _safe_json_parse(response.content, fallback=[])
        if not isinstance(suggestions, list):
            suggestions = []

        crud.update_interaction(db, interaction.id, {"ai_suggested_followups": suggestions})
        return json.dumps({"status": "ok", "interaction_id": interaction.id, "suggestions": suggestions})
    finally:
        db.close()


# ---------------------------------------------------------------------------
# TOOL 5: search_hcp_materials
# ---------------------------------------------------------------------------
@tool
def search_hcp_materials(query: str, category: str = "hcp") -> str:
    """Search for an HCP by name, or search marketing materials/drug samples catalog.
    `category` must be 'hcp' or 'material'. Used to populate the 'Search or select HCP'
    and 'Materials Shared / Samples Distributed' fields.
    """
    db = SessionLocal()
    try:
        if category == "hcp":
            results = crud.search_hcps(db, query)
            payload = [{"id": h.id, "name": h.name, "specialty": h.specialty, "hospital": h.hospital} for h in results]
        else:
            results = crud.search_materials(db, query)
            payload = [{"id": m.id, "name": m.name, "kind": m.kind, "product": m.product} for m in results]
        return json.dumps({"status": "ok", "category": category, "results": payload})
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    summarize_notes,
    suggest_followups,
    search_hcp_materials,
]
