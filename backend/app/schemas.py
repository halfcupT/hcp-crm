from datetime import datetime
from typing import Optional, List, Literal
from pydantic import BaseModel, ConfigDict


# ---------- HCP ----------
class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


# ---------- Material ----------
class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    kind: str
    product: Optional[str] = None


# ---------- Interaction ----------
class InteractionBase(BaseModel):
    hcp_name_raw: Optional[str] = None
    hcp_id: Optional[str] = None
    interaction_type: Literal["Meeting", "Call", "Virtual", "Conference"] = "Meeting"
    interaction_date: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: List[str] = []
    samples_distributed: List[str] = []
    sentiment: Literal["Positive", "Neutral", "Negative"] = "Neutral"
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionCreate(InteractionBase):
    source: Literal["form", "chat"] = "form"
    raw_chat_input: Optional[str] = None


class InteractionUpdate(BaseModel):
    """All fields optional — only supplied fields are patched."""
    hcp_name_raw: Optional[str] = None
    interaction_type: Optional[Literal["Meeting", "Call", "Virtual", "Conference"]] = None
    interaction_date: Optional[datetime] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[str]] = None
    samples_distributed: Optional[List[str]] = None
    sentiment: Optional[Literal["Positive", "Neutral", "Negative"]] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionOut(InteractionBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    source: str
    ai_suggested_followups: List[str] = []
    created_at: datetime
    updated_at: datetime


# ---------- Chat / Agent ----------
class ChatRequest(BaseModel):
    message: str
    # optional: id of an interaction currently being edited via chat
    interaction_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    tool_calls: List[str] = []
    interaction: Optional[InteractionOut] = None
    suggested_followups: List[str] = []
