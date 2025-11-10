import logging
from collections.abc import Sequence
from uuid import UUID

from fastapi import HTTPException
from sqlmodel import Session, select

from besafety.models import (
    Registration,
    RegistrationCreate,
    RegistrationUpdate,
    User,
)

logger = logging.getLogger("uvicorn.error")


async def create_registration(
    *,
    session: Session,
    registration: RegistrationCreate,
    user: User,
) -> Registration:
    db_obj = registration.model_dump()
    db_obj.update({"user_id": user.id})
    db_obj = Registration.model_validate(db_obj)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)

    # if photo:
    #     if photo.content_type and photo.filename:
    #         if not photo.content_type.startswith("image/"):
    #             raise HTTPException(status_code=400, detail="File must be an image")
    #         contents = await photo.read()
    #         db_photo = Photo(
    #             filename=photo.filename,
    #             content_type=photo.content_type,
    #             data=contents,
    #             registration_id=db_obj.id,
    #         )
    #         session.add(db_photo)
    #         session.commit()
    #         session.refresh(db_photo)

    session.refresh(db_obj)
    return db_obj


def read_registrations(
    *, session: Session, skip: int = 0, limit: int = 100
) -> Sequence[Registration]:
    registrations = session.exec(select(Registration).offset(skip).limit(limit)).all()
    return registrations


def read_registration(*, session: Session, registration_id: UUID) -> Registration:
    registration = session.get(Registration, registration_id)
    if not registration:
        raise HTTPException(status_code=404, detail="Registration not found")
    return registration


def update_registration(
    *,
    session: Session,
    registration_id: UUID,
    registration: RegistrationUpdate,
) -> Registration:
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


def delete_registration(*, session: Session, registration_id: UUID) -> dict[str, bool]:
    registration = session.get(Registration, registration_id)
    if not registration:
        raise HTTPException(status_code=404, detail="Registration not found")

    # Delete associated photo if exists
    if registration.photo:
        session.delete(registration.photo)

    session.delete(registration)
    session.commit()
    return {"ok": True}
