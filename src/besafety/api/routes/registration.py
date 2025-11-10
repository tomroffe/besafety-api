import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select

from besafety.api.deps import (
    CurrentUser,
    SessionDep,
    get_current_active_superuser,
)
from besafety.crud.registration import create_registration
from besafety.models import (
    Registration,
    RegistrationCreate,
    RegistrationRead,
    RegistrationUpdate,
)

logger = logging.getLogger("uvicorn.error")

# Router
router = APIRouter(prefix="/registration", tags=["Registration"])


@router.post("/", response_model=Registration)
async def register(
    session: SessionDep,
    user: CurrentUser,
    registration: RegistrationCreate,
) -> Registration:
    db_registration = await create_registration(
        session=session, registration=registration, user=user
    )
    return db_registration


@router.get("/", response_model=list[RegistrationRead])
def registrations(
    session: SessionDep,
    user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
):
    if not user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="The user doesn't have enough privileges",
        )
    registrations = session.exec(select(Registration).offset(skip).limit(limit)).all()
    return registrations


@router.get("/{registration_id}", response_model=RegistrationRead)
def registration(session: SessionDep, registration_id: UUID, user: CurrentUser):
    registration = session.get(Registration, registration_id)
    if not registration:
        raise HTTPException(status_code=404, detail="Registration not found")

    if registration.user_id == user.id or user.is_superuser:
        return registration
    else:
        raise HTTPException(
            status_code=403,
            detail="The user doesn't have enough privileges",
        )


@router.patch(
    "/{registration_id}",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=RegistrationRead,
)
def update(
    session: SessionDep,
    registration_id: UUID,
    registration: RegistrationUpdate,
):
    db_registration = session.get(Registration, registration_id)
    if not db_registration:
        raise HTTPException(status_code=404, detail="Registration not found")

    update_data = registration.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_registration, field, value)

    session.add(db_registration)
    session.commit()
    session.refresh(db_registration)
    return db_registration


@router.delete(
    "/{registration_id}",
    dependencies=[Depends(get_current_active_superuser)],
)
def delete(
    *,
    session: SessionDep,
    registration_id: UUID,
):
    registration = session.get(Registration, registration_id)
    if not registration:
        raise HTTPException(status_code=404, detail="Registration not found")

    # Delete associated photo if exists
    if registration.photo:
        session.delete(registration.photo)

    session.delete(registration)
    session.commit()
    return {"ok": True}
