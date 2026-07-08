"""
Thin wrapper around Groq so the rest of the app never talks to the SDK
directly. Two helpers:

- chat_json(...)  -> ask the model for structured JSON (entity extraction)
- chat_text(...)  -> ask the model for plain text (suggestions, summaries)
"""
import json
from groq import Groq

from app.config import settings

_client = None


def _require_client():
    global _client
    if _client is None:
        _client = Groq(api_key=settings.require_groq_api_key())
    return _client


def chat_json(system_prompt: str, user_prompt: str, model: str = None) -> dict:
    """Call Groq and force a JSON object back. Falls back to {} on parse failure."""
    client = _require_client()
    model = model or settings.GROQ_MODEL_PRIMARY
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}


def chat_text(system_prompt: str, user_prompt: str, model: str = None) -> str:
    client = _require_client()
    model = model or settings.GROQ_MODEL_CONTEXT
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,
    )
    return resp.choices[0].message.content.strip()
