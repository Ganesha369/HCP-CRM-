import json

from fastapi import APIRouter, Depends, HTTPException
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.agent.graph import build_graph

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    # Save the user's turn for audit / conversation history
    db.add(models.ChatMessage(session_id=payload.session_id, role="user", content=payload.message))
    db.commit()

    history = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == payload.session_id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )
    lc_messages = [
        HumanMessage(content=m.content) if m.role == "user" else AIMessage(content=m.content)
        for m in history
    ]

    try:
        graph = build_graph(db)
        result = graph.invoke({"messages": lc_messages, "active_interaction_id": payload.active_interaction_id})
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="AI assistant request failed. Check the Groq API key, model names, and backend logs.",
        ) from exc

    final_messages = result["messages"]
    reply_text = final_messages[-1].content or "Done."

    # Pull out any interaction id a tool touched, so the frontend can refresh
    interaction_out = None
    tool_used = None
    for m in reversed(final_messages):
        if isinstance(m, ToolMessage):
            tool_used = m.name
            try:
                data = json.loads(m.content)
            except (json.JSONDecodeError, TypeError):
                data = {}
            iid = data.get("interaction_id")
            if iid:
                interaction = db.get(models.Interaction, iid)
                if interaction:
                    interaction_out = interaction
                break

    db.add(models.ChatMessage(session_id=payload.session_id, role="assistant", content=reply_text))
    db.commit()

    return schemas.ChatResponse(reply=reply_text, interaction=interaction_out, tool_used=tool_used)
