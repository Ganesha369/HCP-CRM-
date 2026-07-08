from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/interactions", tags=["interactions"])


@router.get("", response_model=List[schemas.InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(models.Interaction).order_by(models.Interaction.created_at.desc()).all()


@router.get("/materials/search", response_model=List[schemas.MaterialOut])
def search_materials(q: str = "", db: Session = Depends(get_db)):
    query = db.query(models.Material)
    if q:
        query = query.filter(models.Material.name.ilike(f"%{q}%"))
    return query.limit(20).all()


@router.get("/{interaction_id}", response_model=schemas.InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.get(models.Interaction, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.post("", response_model=schemas.InteractionOut, status_code=201)
def create_interaction(payload: schemas.InteractionCreate, db: Session = Depends(get_db)):
    """Used by the STRUCTURED FORM path (no LLM involved — the rep filled
    every field manually)."""
    hcp = db.query(models.HCP).filter(models.HCP.name.ilike(payload.hcp_name_raw)).first()
    if not hcp:
        hcp = models.HCP(name=payload.hcp_name_raw)
        db.add(hcp)
        db.flush()

    interaction = models.Interaction(
        hcp_id=hcp.id,
        date=payload.date or datetime.utcnow(),
        **payload.model_dump(exclude={"date"}),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.put("/{interaction_id}", response_model=schemas.InteractionOut)
def update_interaction(interaction_id: str, payload: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    interaction = db.get(models.Interaction, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(interaction, key, value)
    interaction.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(interaction)
    return interaction


@router.delete("/{interaction_id}", status_code=204)
def delete_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.get(models.Interaction, interaction_id)
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(interaction)
    db.commit()
