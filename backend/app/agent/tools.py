"""
Sales-related tools available to the LangGraph agent.

Every function here is wrapped with @tool so the LLM can call it by name.
Each tool captures a live DB session via `build_tools(db)`, which is called
once per request (see routers/chat.py).

Tools implemented (6 total, spec requires a minimum of 5):
  1. log_interaction      (required)  - creates a new interaction, using the
                                         LLM to extract structured fields out
                                         of a free-text / voice-note style
                                         message.
  2. edit_interaction     (required)  - updates an existing interaction.
  3. get_hcp_details                  - looks up (or creates) an HCP record.
  4. search_materials                 - finds brochures/samples to attach.
  5. analyze_sentiment                - classifies the tone of a note.
  6. suggest_followup                 - proposes next-best-actions for a rep.
"""
import json
from datetime import datetime
from typing import Optional

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app import models
from app.agent.llm import chat_json, chat_text


EXTRACTION_SYSTEM_PROMPT = """You are a data-entry assistant for a pharmaceutical CRM.
Extract structured fields from a field rep's free-text note about a visit to a
Healthcare Professional (HCP). Always respond with a single JSON object with
exactly these keys (use null when you cannot infer a value):

hcp_name (string), interaction_type (one of: meeting, call, email, conference),
attendees (string, comma separated), topics_discussed (string),
materials_shared (string, comma separated), samples_distributed (string, comma separated),
sentiment (one of: positive, neutral, negative), outcomes (string),
follow_up_actions (string)."""

SENTIMENT_SYSTEM_PROMPT = """Classify the overall sentiment of the HCP interaction note.
Respond with a JSON object: {"sentiment": "positive" | "neutral" | "negative", "reason": "<one short sentence>"}."""

FOLLOWUP_SYSTEM_PROMPT = """You are a senior pharma sales coach. Given the details of one HCP
interaction, propose 2-3 concise, concrete next-best-actions for the field rep
(e.g. what to send, what to ask in the next visit). Keep it under 60 words total,
plain text, no numbering markup other than a leading dash per line."""


def build_tools(db: Session):
    """Return the tool list bound to this request's DB session."""

    @tool
    def log_interaction(raw_note: str, hcp_name: Optional[str] = None) -> str:
        """Log a NEW HCP interaction from a free-text note (e.g. typed or
        transcribed from voice). Extracts HCP name, interaction type,
        attendees, topics discussed, materials/samples shared, sentiment,
        outcomes and follow-up actions automatically using the LLM, then
        saves the interaction to the database. Use this whenever the rep
        describes a visit/call that hasn't been logged yet."""
        # Keep extraction in the tool so the graph can retry or compose it with enrichment tools.
        fields = chat_json(EXTRACTION_SYSTEM_PROMPT, raw_note)

        name = hcp_name or fields.get("hcp_name") or "Unknown HCP"
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(name)).first()
        if not hcp:
            hcp = models.HCP(name=name)
            db.add(hcp)
            db.flush()

        interaction = models.Interaction(
            hcp_id=hcp.id,
            hcp_name_raw=name,
            interaction_type=fields.get("interaction_type") or "meeting",
            date=datetime.utcnow(),
            attendees=fields.get("attendees"),
            topics_discussed=fields.get("topics_discussed"),
            materials_shared=fields.get("materials_shared"),
            samples_distributed=fields.get("samples_distributed"),
            sentiment=fields.get("sentiment") or "neutral",
            outcomes=fields.get("outcomes"),
            follow_up_actions=fields.get("follow_up_actions"),
            raw_note=raw_note,
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps({
            "status": "logged",
            "interaction_id": interaction.id,
            "hcp_name": name,
            "sentiment": interaction.sentiment,
            "topics_discussed": interaction.topics_discussed,
        })

    @tool
    def edit_interaction(interaction_id: str, updates_json: str) -> str:
        """Modify a previously logged interaction. `interaction_id` is the id
        returned by log_interaction. `updates_json` is a JSON string with any
        of these keys to change: interaction_type, attendees,
        topics_discussed, materials_shared, samples_distributed, sentiment,
        outcomes, follow_up_actions. Use this when the rep says something
        like "actually add X" or "change the sentiment to positive" about an
        interaction that already exists."""
        interaction = db.get(models.Interaction, interaction_id)
        if not interaction:
            return json.dumps({"status": "error", "message": "interaction not found"})

        try:
            updates = json.loads(updates_json)
        except json.JSONDecodeError:
            return json.dumps({"status": "error", "message": "updates_json was not valid JSON"})

        allowed = {
            "interaction_type", "attendees", "topics_discussed", "materials_shared",
            "samples_distributed", "sentiment", "outcomes", "follow_up_actions",
        }
        for key, value in updates.items():
            if key in allowed and value is not None:
                setattr(interaction, key, value)

        interaction.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(interaction)
        return json.dumps({"status": "updated", "interaction_id": interaction.id})

    @tool
    def get_hcp_details(name: str) -> str:
        """Look up an HCP (doctor) by name to auto-fill their specialty and
        hospital, or register them as a new HCP if they don't exist yet."""
        hcp = db.query(models.HCP).filter(models.HCP.name.ilike(f"%{name}%")).first()
        if not hcp:
            hcp = models.HCP(name=name)
            db.add(hcp)
            db.commit()
            db.refresh(hcp)
            return json.dumps({"status": "created", "id": hcp.id, "name": hcp.name})
        return json.dumps({
            "status": "found", "id": hcp.id, "name": hcp.name,
            "specialty": hcp.specialty, "hospital": hcp.hospital,
        })

    @tool
    def search_materials(query: str) -> str:
        """Search the catalog of marketing materials/brochures and drug
        samples by name, for the 'Materials Shared / Samples Distributed'
        fields. Returns matches, or creates a new catalog entry if nothing
        matches so it can be attached to the interaction."""
        matches = db.query(models.Material).filter(models.Material.name.ilike(f"%{query}%")).all()
        if matches:
            return json.dumps([{"id": m.id, "name": m.name, "category": m.category} for m in matches])
        # Create a lightweight catalog placeholder so reps can attach newly mentioned assets immediately.
        new_material = models.Material(name=query, category="brochure")
        db.add(new_material)
        db.commit()
        db.refresh(new_material)
        return json.dumps([{"id": new_material.id, "name": new_material.name, "category": "brochure", "status": "created"}])

    @tool
    def analyze_sentiment(text: str) -> str:
        """Classify the sentiment (positive/neutral/negative) of a note about
        an HCP interaction, with a short reason. Useful when the rep hasn't
        stated sentiment explicitly."""
        result = chat_json(SENTIMENT_SYSTEM_PROMPT, text)
        return json.dumps(result or {"sentiment": "neutral", "reason": "unable to classify"})

    @tool
    def suggest_followup(interaction_id: str) -> str:
        """Generate 2-3 suggested next-best-actions for the rep based on an
        already-logged interaction, and save them to that interaction."""
        interaction = db.get(models.Interaction, interaction_id)
        if not interaction:
            return json.dumps({"status": "error", "message": "interaction not found"})

        # Send only CRM-safe context needed for next-best-action generation.
        context = (
            f"HCP: {interaction.hcp_name_raw}\n"
            f"Topics discussed: {interaction.topics_discussed}\n"
            f"Sentiment: {interaction.sentiment}\n"
            f"Outcomes: {interaction.outcomes}\n"
        )
        suggestions = chat_text(FOLLOWUP_SYSTEM_PROMPT, context)
        interaction.suggested_next_steps = suggestions
        db.commit()
        return json.dumps({"status": "ok", "suggestions": suggestions})

    return [
        log_interaction,
        edit_interaction,
        get_hcp_details,
        search_materials,
        analyze_sentiment,
        suggest_followup,
    ]
