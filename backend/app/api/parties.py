from fastapi import APIRouter, Depends
from sqlalchemy import or_
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.party import Party, PartyRole
from app.schemas import (
    PartyCreate,
    PartyResponse,
    PartyRoleCreate,
    PartyRoleResponse,
)

router = APIRouter(prefix="/api/parties", tags=["Parties"])


@router.post("/", response_model=PartyResponse)
def create_party(data: PartyCreate, db: Session = Depends(get_db)):
    party = Party(
        name=data.name,
        phone=data.phone,
        address=data.address,
    )
    db.add(party)
    db.flush()

    role = PartyRole(party_id=party.id, role="general")
    db.add(role)
    db.flush()

    return party


@router.get("/", response_model=list[PartyResponse])
def list_parties(
    role: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = db.query(Party)

    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.filter(or_(Party.name.ilike(term), Party.phone.ilike(term)))

    if role:
        role_ids = [
            r.party_id
            for r in db.query(PartyRole.party_id)
            .filter(PartyRole.role == role)
            .all()
        ]
        stmt = stmt.filter(Party.id.in_(role_ids))

    return stmt.filter(Party.is_active.is_(True)).all()


@router.get("/with-roles")
def list_parties_with_roles(
    role: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    """Frontend-friendly party list with role names in one request."""
    stmt = db.query(Party).filter(Party.is_active.is_(True))
    if search:
        term = f"%{search.strip()}%"
        stmt = stmt.filter(or_(Party.name.ilike(term), Party.phone.ilike(term)))
    if role:
        stmt = stmt.join(PartyRole, PartyRole.party_id == Party.id).filter(PartyRole.role == role)

    parties = stmt.order_by(Party.name.asc()).all()
    return [
        {
            "id": party.id,
            "name": party.name,
            "phone": party.phone,
            "address": party.address,
            "is_active": party.is_active,
            "created_at": party.created_at,
            "roles": sorted({r.role for r in party.roles}),
        }
        for party in parties
    ]


@router.get("/{party_id}", response_model=PartyResponse)
def get_party(party_id: int, db: Session = Depends(get_db)):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")
    return party


@router.post("/{party_id}/roles", response_model=PartyRoleResponse)
def add_party_role(
    party_id: int,
    data: PartyRoleCreate,
    db: Session = Depends(get_db),
):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    existing = db.query(PartyRole).filter(
        PartyRole.party_id == party_id,
        PartyRole.role == data.role,
    ).first()

    if existing:
        return existing

    role = PartyRole(party_id=party_id, role=data.role)
    db.add(role)
    db.flush()

    return role


class PartyUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    address: str | None = None


@router.put("/{party_id}", response_model=PartyResponse)
def update_party(
    party_id: int,
    data: PartyUpdate,
    db: Session = Depends(get_db),
):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    if data.name is not None:
        party.name = data.name
    if data.phone is not None:
        party.phone = data.phone
    if data.address is not None:
        party.address = data.address

    db.flush()
    return party


@router.delete("/{party_id}")
def deactivate_party(party_id: int, db: Session = Depends(get_db)):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    party.is_active = False
    db.flush()

    return {"message": f"Party {party.name} deactivated."}


@router.get("/{party_id}/roles", response_model=list[PartyRoleResponse])
def list_party_roles(party_id: int, db: Session = Depends(get_db)):
    party = db.get(Party, party_id)
    if not party:
        raise ValueError(f"Party {party_id} not found.")

    return db.query(PartyRole).filter(PartyRole.party_id == party_id).all()


@router.delete("/{party_id}/roles/{role_id}")
def remove_party_role(
    party_id: int,
    role_id: int,
    db: Session = Depends(get_db),
):
    role = db.query(PartyRole).filter(
        PartyRole.id == role_id,
        PartyRole.party_id == party_id,
    ).first()

    if not role:
        raise ValueError(f"Role {role_id} not found for party {party_id}.")

    db.delete(role)
    db.flush()

    return {"message": "Role removed."}
