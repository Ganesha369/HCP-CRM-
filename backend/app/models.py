"""
Database tables.

HCP           - a doctor / healthcare professional the rep visits
Material      - a marketing brochure / sample that can be shared
Interaction   - one logged visit/call with an HCP
ChatMessage   - stores the conversational log per interaction (audit trail)
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum

from app.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


class Sentiment(str, enum.Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"


class InteractionType(str, enum.Enum):
    meeting = "meeting"
    call = "call"
    email = "email"
    conference = "conference"


class HCP(Base):
    __tablename__ = "hcps"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    specialty = Column(String, nullable=True)
    hospital = Column(String, nullable=True)

    interactions = relationship("Interaction", back_populates="hcp")


class Material(Base):
    __tablename__ = "materials"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String, nullable=False)
    category = Column(String, default="brochure")  # brochure | sample


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String, primary_key=True, default=gen_id)
    hcp_id = Column(String, ForeignKey("hcps.id"), nullable=True)
    hcp_name_raw = Column(String, nullable=True)  # fallback if HCP not in DB yet

    interaction_type = Column(Enum(InteractionType), default=InteractionType.meeting)
    date = Column(DateTime, default=datetime.utcnow)
    attendees = Column(Text, nullable=True)
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)      # comma separated names
    samples_distributed = Column(Text, nullable=True)   # comma separated names
    sentiment = Column(Enum(Sentiment), default=Sentiment.neutral)
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    suggested_next_steps = Column(Text, nullable=True)  # AI-generated

    raw_note = Column(Text, nullable=True)  # original free-text / voice note transcript
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=gen_id)
    session_id = Column(String, index=True)
    role = Column(String)  # user | assistant
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
