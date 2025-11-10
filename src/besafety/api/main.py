from fastapi import APIRouter

from besafety.api.routes import (
    auth,
    course,
    instructors_checklist,
    login,
    photo,
    registration,
    users,
    utils,
)

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(photo.router)
api_router.include_router(registration.router)
api_router.include_router(course.router)
api_router.include_router(instructors_checklist.router)
api_router.include_router(auth.router)


# if settings.ENVIRONMENT == "local":
#     api_router.include_router(private.router)
