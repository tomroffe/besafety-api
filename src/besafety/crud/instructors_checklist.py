import logging
from collections.abc import Sequence

from fastapi import HTTPException
from sqlmodel import Session, select

from besafety.models import (
    InstructorsChecklist,
    InstructorsChecklistCreate,
    InstructorsChecklistUpdate,
    User,
)

logger = logging.getLogger("uvicorn.error")


async def create_instructors_checklist(
    *,
    session: Session,
    checklist: InstructorsChecklistCreate,
    user: User,
) -> InstructorsChecklist:
    """
    Create a new instructors checklist.
    """
    db_obj = checklist.model_dump()
    db_obj.update({"added_by": user.id})
    db_obj = InstructorsChecklist.model_validate(db_obj)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def read_instructors_checklists(
    *, session: Session, skip: int = 0, limit: int = 100
) -> Sequence[InstructorsChecklist]:
    """
    Retrieve a list of instructors checklists with pagination.
    """
    checklists = session.exec(
        select(InstructorsChecklist).offset(skip).limit(limit)
    ).all()
    return checklists


def read_instructors_checklist(
    *, session: Session, checklist_id: int
) -> InstructorsChecklist:
    """
    Retrieve a single instructors checklist by ID.
    """
    checklist = session.get(InstructorsChecklist, checklist_id)
    if not checklist:
        raise HTTPException(status_code=404, detail="Checklist not found")
    return checklist


def update_instructors_checklist(
    *,
    session: Session,
    checklist_id: int,
    checklist_update: InstructorsChecklistUpdate,
) -> InstructorsChecklist:
    """
    Update an existing instructors checklist.
    Only fields provided in the update payload are modified.
    """
    db_checklist = session.get(InstructorsChecklist, checklist_id)
    if not db_checklist:
        raise HTTPException(status_code=404, detail="Checklist not found")

    update_data = checklist_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_checklist, field, value)

    # Update timestamp
    from datetime import date

    db_checklist.last_update = date.today()

    session.add(db_checklist)
    session.commit()
    session.refresh(db_checklist)
    return db_checklist


def delete_instructors_checklist(
    *, session: Session, checklist_id: int
) -> dict[str, bool]:
    """
    Delete an instructors checklist by ID.
    """
    checklist = session.get(InstructorsChecklist, checklist_id)
    if not checklist:
        raise HTTPException(status_code=404, detail="Checklist not found")

    session.delete(checklist)
    session.commit()
    return {"ok": True}
