from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from besafety.models import Photo

router = APIRouter(prefix="/photos", tags=["photos"])


# CRUD Functions
def create_photo(db: Session, photo: Photo) -> Photo:
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return photo


def get_photo(db: Session, photo_id: UUID) -> Photo | None:
    return db.get(Photo, photo_id)


def get_photos(db: Session, skip: int = 0, limit: int = 100) -> list[Photo]:
    statement = select(Photo).offset(skip).limit(limit)
    return db.exec(statement).all()  # type: ignore


def get_photos_by_registration(
    db: Session, registration_id: UUID, skip: int = 0, limit: int = 100
) -> list[Photo]:
    statement = (
        select(Photo)
        .where(Photo.registration_id == registration_id)
        .offset(skip)
        .limit(limit)
    )
    return db.exec(statement).all()  # type: ignore


def delete_photo(db: Session, photo_id: UUID) -> bool:
    photo = db.get(Photo, photo_id)
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    db.delete(photo)
    db.commit()
    return True
