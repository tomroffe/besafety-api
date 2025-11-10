import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session, select

from besafety.models import Course, CourseCreate, CourseUpdate, User


def create_course(
    *, session: Session, course_create: CourseCreate, user: User
) -> Course:
    db_obj = course_create.model_dump()
    db_obj.update({"last_update": datetime.now(timezone.utc), "added_by": user.id})
    db_obj = Course.model_validate(db_obj)
    session.add(db_obj)
    session.commit()
    session.refresh(db_obj)
    return db_obj


def update_course(*, session: Session, course: Course, update: CourseUpdate) -> Any:
    user_data = update.model_dump(exclude_unset=True)
    extra_data = {"last_update": datetime.now(timezone.utc)}
    course.sqlmodel_update(user_data, update=extra_data)
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


def get_course_by_id(*, session: Session, id: uuid.UUID) -> Course | None:
    statement = select(Course).where(Course.id == id)
    session_course = session.exec(statement).first()
    return session_course


def get_course_by_date(*, session: Session, date: datetime) -> Sequence[Course] | None:
    query = select(Course).where(Course.start_date >= date, Course.end_date <= date)
    session_course = session.exec(query).all()
    return session_course
