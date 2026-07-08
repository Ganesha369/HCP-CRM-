from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class InteractionBase(BaseModel):
    hcp_name_raw: Optional[str] = None
    interaction_type: Optional[str] = "meeting"
    date: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = "neutral"
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionCreate(InteractionBase):
    hcp_name_raw: str


class InteractionUpdate(BaseModel):
    hcp_name_raw: Optional[str] = None
    interaction_type: Optional[str] = None
    date: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionOut(InteractionBase):
    id: str
    suggested_next_steps: Optional[str] = None
    raw_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MaterialOut(BaseModel):
    id: str
    name: str
    category: str

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    session_id: str
    message: str
    # if the user is editing a specific interaction via chat
    active_interaction_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    interaction: Optional[InteractionOut] = None
    tool_used: Optional[str] = None
