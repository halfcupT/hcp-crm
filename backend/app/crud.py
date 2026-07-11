from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app import models


# ---------- HCP ----------
def find_hcp_by_name(db: Session, name: str):
    if not name:
        return None
    return (
        db.query(models.HCP)
        .filter(models.HCP.name.ilike(f"%{name}%"))
        .first()
    )


def search_hcps(db: Session, query: str, limit: int = 10):
    q = db.query(models.HCP)
    if query:
        q = q.filter(models.HCP.name.ilike(f"%{query}%"))
    return q.limit(limit).all()


def create_hcp(db: Session, hcp_in) -> models.HCP:
    hcp = models.HCP(**hcp_in.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


# ---------- Materials ----------
def search_materials(db: Session, query: str = "", kind: str = None, limit: int = 10):
    q = db.query(models.Material)
    if query:
        q = q.filter(models.Material.name.ilike(f"%{query}%"))
    if kind:
        q = q.filter(models.Material.kind == kind)
    return q.limit(limit).all()


# ---------- Interactions ----------
def create_interaction(db: Session, data: dict) -> models.Interaction:
    # Try to resolve hcp_name_raw to an existing HCP record
    hcp_id = data.get("hcp_id")
    hcp_name_raw = data.get("hcp_name_raw")
    if not hcp_id and hcp_name_raw:
        match = find_hcp_by_name(db, hcp_name_raw)
        if match:
            hcp_id = match.id

    interaction = models.Interaction(
        hcp_id=hcp_id,
        hcp_name_raw=hcp_name_raw,
        interaction_type=data.get("interaction_type", "Meeting"),
        interaction_date=data.get("interaction_date") or datetime.utcnow(),
        attendees=data.get("attendees"),
        topics_discussed=data.get("topics_discussed"),
        materials_shared=data.get("materials_shared", []),
        samples_distributed=data.get("samples_distributed", []),
        sentiment=data.get("sentiment", "Neutral"),
        outcomes=data.get("outcomes"),
        follow_up_actions=data.get("follow_up_actions"),
        ai_suggested_followups=data.get("ai_suggested_followups", []),
        source=data.get("source", "form"),
        raw_chat_input=data.get("raw_chat_input"),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: str):
    return db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()


def list_interactions(db: Session, limit: int = 50):
    return (
        db.query(models.Interaction)
        .order_by(models.Interaction.created_at.desc())
        .limit(limit)
        .all()
    )


def update_interaction(db: Session, interaction_id: str, patch: dict):
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return None
    for key, value in patch.items():
        if value is not None and hasattr(interaction, key):
            setattr(interaction, key, value)
    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return interaction


def delete_interaction(db: Session, interaction_id: str):
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return False
    db.delete(interaction)
    db.commit()
    return True


def most_recent_interaction(db: Session):
    return (
        db.query(models.Interaction)
        .order_by(models.Interaction.created_at.desc())
        .first()
    )
