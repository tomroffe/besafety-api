import logging

from fastapi import APIRouter, Depends, HTTPException

from besafety.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from besafety.crud.instructors_checklist import (
    create_instructors_checklist,
    delete_instructors_checklist,
    read_instructors_checklist,
    read_instructors_checklists,
    update_instructors_checklist,
)
from besafety.models import (
    InstructorsChecklistCreate,
    InstructorsChecklistPublic,
    InstructorsChecklistsPublic,
    InstructorsChecklistUpdate,
)

logger = logging.getLogger("uvicorn.error")


# Router
router = APIRouter(prefix="/instructors-checklist", tags=["Instructors Checklist"])


@router.post("/", response_model=InstructorsChecklistPublic)
async def create_checklist(
    session: SessionDep,
    user: CurrentUser,
    checklist: InstructorsChecklistCreate,
) -> InstructorsChecklistPublic:
    """
    Create a new instructors checklist.
    """
    db_checklist = await create_instructors_checklist(
        session=session, checklist=checklist, user=user
    )
    return InstructorsChecklistPublic.from_orm(db_checklist)


@router.get("/", response_model=InstructorsChecklistsPublic)
def list_checklists(
    session: SessionDep,
    user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
):
    """
    Retrieve all checklists (superuser only).
    """
    if not user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="The user doesn't have enough privileges",
        )
    checklists = read_instructors_checklists(session=session, skip=skip, limit=limit)
    return InstructorsChecklistsPublic(data=list(checklists), count=len(checklists))


@router.get("/{checklist_id}", response_model=InstructorsChecklistPublic)
def get_checklist(
    session: SessionDep,
    checklist_id: int,
    user: CurrentUser,
):
    """
    Get a specific checklist by ID.
    Only accessible by the creator or superuser.
    """
    checklist = read_instructors_checklist(session=session, checklist_id=checklist_id)
    if checklist.added_by == user.id or user.is_superuser:
        return InstructorsChecklistPublic.from_orm(checklist)
    else:
        raise HTTPException(
            status_code=403,
            detail="The user doesn't have enough privileges",
        )


@router.patch(
    "/{checklist_id}",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=InstructorsChecklistPublic,
)
def update_checklist(
    session: SessionDep,
    checklist_id: int,
    checklist_update: InstructorsChecklistUpdate,
):
    """
    Update a checklist (superuser only).
    """
    db_checklist = update_instructors_checklist(
        session=session,
        checklist_id=checklist_id,
        checklist_update=checklist_update,
    )
    return InstructorsChecklistPublic.from_orm(db_checklist)


@router.delete(
    "/{checklist_id}",
    dependencies=[Depends(get_current_active_superuser)],
)
def remove_checklist(
    session: SessionDep,
    checklist_id: int,
):
    """
    Delete a checklist (superuser only).
    """
    delete_instructors_checklist(session=session, checklist_id=checklist_id)
    return {"ok": True}
