import uuid
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from sqlmodel import SQLModel

from besafety.api.deps import SessionDep
from besafety.crud.photo import (
    create_photo,
    delete_photo,
    get_photo,
    get_photos,
    get_photos_by_registration,
)
from besafety.models import Message, Photo, Registration


# For response models, optionally create a read model without 'data' to avoid sending large bytes
class PhotoRead(SQLModel):
    id: uuid.UUID
    filename: str
    content_type: str
    registraion_id: uuid.UUID | None


class PhotoRegistrationRead(SQLModel):
    id: uuid.UUID
    filename: str
    content_type: str
    registraion: Registration | None


class PhotoData(SQLModel):
    data: bytes | None = None  # type: ignore


router = APIRouter(prefix="/photos", tags=["Photos"])


# API Route Handlers
@router.post("/", response_model=PhotoRead)
def add(db: SessionDep, registration_id: UUID, file: UploadFile = File(...)):
    photo: Photo
    if file.content_type and file.filename:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image")
        data = file.file.read()
        photo = Photo(
            filename=file.filename,
            content_type=file.content_type,
            data=data,
            registration_id=registration_id,
        )

        db_photo = create_photo(db, photo)

        return PhotoRead(
            id=db_photo.id,
            filename=db_photo.filename,
            content_type=db_photo.content_type,
            registraion_id=db_photo.registration_id,
        )


@router.get("/{photo_id}", response_model=PhotoRegistrationRead)
def photo(
    db: SessionDep,
    photo_id: UUID,
) -> PhotoRegistrationRead:
    photo = get_photo(db, photo_id)
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")

    return PhotoRegistrationRead(
        id=photo.id,
        filename=photo.filename,
        content_type=photo.content_type,
        registraion=photo.registration,
    )


@router.get("/", response_model=list[PhotoRegistrationRead])
def photos(db: SessionDep, skip: int = 0, limit: int = 100):
    response: list[PhotoRegistrationRead] = []
    photos = get_photos(db, skip=skip, limit=limit)
    for photo in photos:
        response.append(
            PhotoRegistrationRead(
                id=photo.id,
                filename=photo.filename,
                content_type=photo.content_type,
                registraion=photo.registration,
            )
        )

    return response


@router.get(
    "/registration/{registration_id}", response_model=list[PhotoRegistrationRead]
)
def photos_by_registration(
    db: SessionDep, registration_id: UUID, skip: int = 0, limit: int = 100
):
    response: list[PhotoRegistrationRead] = []
    photos = get_photos_by_registration(db, registration_id, skip=skip, limit=limit)
    for photo in photos:
        response.append(
            PhotoRegistrationRead(
                id=photo.id,
                filename=photo.filename,
                content_type=photo.content_type,
                registraion=photo.registration,
            )
        )

    return response


@router.delete("/{photo_id}", response_model=Message)
def delete(
    db: SessionDep,
    photo_id: UUID,
) -> Message:
    if delete_photo(db, photo_id):
        return Message(message="Photo deleted")
    else:
        return Message(message="Deleting photo failed")


# Optional: Endpoint to serve image data as response
@router.get("/{photo_id}/image")
def image(
    db: SessionDep,
    photo_id: UUID,
):
    photo = get_photo(db, photo_id)
    if not photo:
        raise HTTPException(status_code=404, detail="Image not found")
    return Response(content=photo.data, media_type=photo.content_type)
