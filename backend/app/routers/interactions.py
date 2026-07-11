from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import crud, schemas

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("", response_model=list[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return crud.list_interactions(db)


@router.post("", response_model=schemas.InteractionOut)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Used by the structured form (left side of the screen)."""
    interaction = crud.create_interaction(db, payload.model_dump())
    return interaction


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = crud.get_interaction(db, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.patch("/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: str, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    updated = crud.update_interaction(db, interaction_id, payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return updated


@router.delete("/{interaction_id}")
def delete_interaction(interaction_id: str, db: Session = Depends(get_db)):
    ok = crud.delete_interaction(db, interaction_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return {"status": "deleted"}


@router.get("/search/hcps")
def search_hcps(q: str = "", db: Session = Depends(get_db)):
    results = crud.search_hcps(db, q)
    return [{"id": h.id, "name": h.name, "specialty": h.specialty} for h in results]


@router.get("/search/materials")
def search_materials(q: str = "", kind: str = None, db: Session = Depends(get_db)):
    results = crud.search_materials(db, q, kind)
    return [{"id": m.id, "name": m.name, "kind": m.kind} for m in results]
