import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import func, select

from besafety.api.deps import (
    SessionDep,
    get_current_active_superuser,
    get_current_user,
)
from besafety.crud import course as crud
from besafety.models import (
    Course,
    CourseCreate,
    CoursePublic,
    CoursesPublic,
    CourseUpdate,
    Message,
    User,
)

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get(
    "/",
    response_model=CoursesPublic,
)
def read_courses(session: SessionDep, skip: int = 0, limit: int = 100) -> Any:
    """
    Retrieve courses.
    """

    count_statement = select(func.count()).select_from(Course)
    count = session.exec(count_statement).one()

    statement = select(Course).offset(skip).limit(limit)
    courses = session.exec(statement).all()

    return CoursesPublic(data=courses, count=count)  # type: ignore


@router.post(
    "/",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=CoursePublic,
)
def create_course(
    session: SessionDep,
    course_in: CourseCreate,
    user: Annotated[User, Depends(get_current_user)],
) -> Any:
    """
    Create course.
    """
    course_create = CourseCreate.model_validate(course_in)
    course = crud.create_course(session=session, course_create=course_create, user=user)
    return course


@router.get("/{course_id}", response_model=CoursePublic)
def read_course_by_id(session: SessionDep, course_id: uuid.UUID) -> Any:
    """
    Get a specific course by id.
    """
    course = session.get(Course, course_id)
    return course


@router.patch(
    "/{course_id}",
    dependencies=[Depends(get_current_active_superuser)],
    response_model=CoursePublic,
)
def update_course(
    *,
    session: SessionDep,
    course_id: uuid.UUID,
    course_in: CourseUpdate,
    user: Annotated[User, Depends(get_current_user)],
) -> Any:
    """
    Update a course.
    """

    db_course = session.get(Course, course_id)
    if not db_course:
        raise HTTPException(
            status_code=404,
            detail="The course with this id does not exist in the system",
        )
        # TODO: add user to update
    db_course = crud.update_course(session=session, course=db_course, update=course_in)
    return db_course


@router.delete("/{course_id}", dependencies=[Depends(get_current_active_superuser)])
def delete_course(session: SessionDep, course_id: uuid.UUID) -> Message:
    """
    Delete a course.
    """
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    session.delete(course)
    session.commit()
    return Message(message="Course deleted successfully")
