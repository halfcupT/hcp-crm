import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Text, DateTime, ForeignKey, Enum, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    """A Healthcare Professional (doctor) that field reps interact with."""
    __tablename__ = "hcps"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255), nullable=True)
    hospital = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp")


class Material(Base):
    """Marketing material or drug sample that can be shared/distributed."""
    __tablename__ = "materials"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    # 'material' = brochure/leave-behind, 'sample' = physical drug sample
    kind = Column(Enum("material", "sample", name="material_kind"), default="material")
    product = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Interaction(Base):
    """A single logged HCP interaction (visit/call/meeting)."""
    __tablename__ = "interactions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    hcp_id = Column(UUID(as_uuid=False), ForeignKey("hcps.id"), nullable=True)
    hcp_name_raw = Column(String(255), nullable=True)  # fallback if HCP not matched in DB

    interaction_type = Column(
        Enum("Meeting", "Call", "Virtual", "Conference", name="interaction_type"),
        default="Meeting",
    )
    interaction_date = Column(DateTime, default=datetime.utcnow)
    attendees = Column(Text, nullable=True)
    topics_discussed = Column(Text, nullable=True)

    materials_shared = Column(JSON, default=list)   # list of material names/ids
    samples_distributed = Column(JSON, default=list)  # list of sample names/ids

    sentiment = Column(
        Enum("Positive", "Neutral", "Negative", name="sentiment_type"),
        default="Neutral",
    )
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    ai_suggested_followups = Column(JSON, default=list)

    source = Column(Enum("form", "chat", name="source_type"), default="form")
    raw_chat_input = Column(Text, nullable=True)  # original free-text, if logged via chat

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
