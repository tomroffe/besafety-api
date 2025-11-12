import uuid
from datetime import date, datetime, timezone
from enum import Enum as PyEnum

from pydantic import BaseModel, EmailStr
from pydantic_extra_types.phone_numbers import PhoneNumber
from sqlmodel import Column, Field, Index, LargeBinary, Relationship, SQLModel
from sqlmodel import Enum as SQLEnum


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    name: str | None = Field(default=None, max_length=255)
    given_name: str | None = Field(default=None, max_length=255)
    family_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=40)


class UserCreateSocial(UserBase):
    name: str | None = Field(default=None, max_length=255)
    email: EmailStr = Field(max_length=255)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=40)
    full_name: str | None = Field(default=None, max_length=255)
    given_name: str | None = Field(default=None, max_length=255)
    family_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=40)
    last_login: datetime | None = Field(default=None, nullable=True)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)
    given_name: str | None = Field(default=None, max_length=255)
    family_name: str | None = Field(default=None, max_length=255)
    last_login: datetime | None = Field(default=None, nullable=True)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=40)
    new_password: str = Field(min_length=8, max_length=40)


# Database model, database table inferred from class name
class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created: datetime = Field(default=datetime.now(timezone.utc), nullable=True)
    last_login: datetime | None = Field(default=None, nullable=True)
    hashed_password: str | None = Field(default=None)
    registrations: list["Registration"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    providers: list["UserSocialProvider"] = Relationship(
        back_populates="user", cascade_delete=True
    )


class UserSocialProvider(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, nullable=False)
    provider: str = Field(
        max_length=50,
        nullable=False,
        index=True,
        description="google | microsoft | apple",
    )
    provider_id: str = Field(
        max_length=255,
        nullable=False,
        index=True,
        description="The 'sub' claim from the provider",
    )
    user_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    user: User = Relationship(back_populates="providers")

    __table_args__ = (
        Index(
            "ix_user_social_provider_user_provider",
            "user_id",
            "provider",
            unique=True,
            postgresql_using="btree",
        ),
        Index(
            "ix_user_social_provider_provider_id",
            "provider",
            "provider_id",
            unique=True,
            postgresql_using="btree",
        ),
    )


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    created: datetime
    last_login: datetime


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=40)


class Title(str, PyEnum):
    MR = "Mr"
    MRS = "Mrs"
    MS = "Ms"
    MISS = "Miss"
    DR = "Dr"
    PROF = "Prof"
    OTHER = "Other"


class RegistrationBase(SQLModel):
    title: Title = Field(sa_column=Column(SQLEnum(Title)))
    first_name: str
    middle_names: str | None = None
    family_name: str
    phone_number: PhoneNumber
    address_a: str
    address_b: str | None = None
    city: str | None
    state_province_region: str | None = None
    postcode: str
    country: str
    dob: date
    gov_id: str
    gov_id_type: str
    irata_number: int = Field(index=True)
    assessment_level: int
    agreed_legal: bool = Field(default=False)

    # @field_validator("first_name", "family_name")
    # @classmethod
    # def validate_name(cls, v: str) -> str:
    #     if not v.strip():
    #         raise ValueError("Name cannot be empty")
    #     if len(v) > 50:
    #         raise ValueError("Name too long")
    #     if not v.replace(" ", "").replace("-", "").isalpha():
    #         raise ValueError("Name should contain only letters, spaces, or hyphens")
    #     return v.strip()
    #
    # @field_validator("dob")
    # @classmethod
    # def validate_dob(cls, v: datetime.date) -> datetime.date:
    #     today = datetime.date.today()
    #     if v > today:
    #         raise ValueError("Date of birth cannot be in the future")
    #     if v.year < 1900:
    #         raise ValueError("Date of birth too far in the past")
    #     return v
    #


# Database model, database table inferred from class name
class Registration(RegistrationBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    date: datetime = Field(default=datetime.now(timezone.utc))

    photo: "Photo" = Relationship(back_populates="registration")

    course_id: uuid.UUID | None = Field(
        default=None, foreign_key="course.id", nullable=True
    )
    course: "Course" = Relationship(back_populates="registrations")

    user_id: uuid.UUID = Field(foreign_key="user.id")
    user: User = Relationship(back_populates="registrations")  # type: ignore


#
# SQLModel for Photo table
class Photo(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    filename: str
    content_type: str
    data: bytes = Field(sa_column=Column(LargeBinary))

    registration_id: uuid.UUID = Field(foreign_key="registration.id")
    registration: Registration = Relationship(back_populates="photo")


# Properties to return via API, id is always required
class RegistrationPublic(RegistrationBase):
    id: uuid.UUID


class RegistrationsPublic(SQLModel):
    data: list[RegistrationPublic]
    count: int


class RegistrationCreate(RegistrationBase):
    pass


class RegistrationUpdate(SQLModel):
    title: Title | None = None
    first_name: str | None = None
    middle_names: str | None = None
    family_name: str | None = None
    phone_number: str | None = None  # Assuming PhoneNumber is str
    address_a: str | None = None
    address_b: str | None = None
    city: str | None = None
    state_province_region: str | None = None
    postcode: str | None = None
    country: str | None = None
    dob: date | None = None
    gov_id: str | None = None
    gov_id_type: str | None = None
    irata_number: int | None = None
    assessment_level: int | None = None
    agreed_legal: bool | None = None


class RegistrationRead(RegistrationBase):
    id: uuid.UUID
    date: datetime


# JSON payload containing access token
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


# Contents of JWT token
class TokenPayload(BaseModel):
    sub: str
    provider: str = "local"
    scope: str
    exp: int
    iat: int


# class IRATALevel(int, Enum):
#     LEVEL1 = 1
#     LEVEL2 = 2
#     LEVEL3 = 3


# Base Class
class CourseBase(SQLModel):
    name: str
    description: str
    start_date: datetime
    end_date: datetime


# Properties to receive via API on creation
class CourseCreate(CourseBase):
    name: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=1, max_length=255)
    start_date: datetime = Field()
    end_date: datetime = Field()


# Properties to receive via API on update, all are optional
class CourseUpdate(CourseBase):
    name: str | None = Field(min_length=3, max_length=100)  # type: ignore
    description: str | None = Field(min_length=1, max_length=255)  # type: ignore
    start_date: datetime | None = Field()  # type: ignore
    end_date: datetime | None = Field()  # type: ignore


# Database model, database table inferred from class name
class Course(CourseBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    added_by: uuid.UUID = Field(foreign_key="user.id")
    last_update: datetime
    date_added: datetime = Field(default=datetime.now(timezone.utc))

    registrations: list["Registration"] = Relationship(back_populates="course")


# Properties to return via API, id is always required
class CoursePublic(CourseBase):
    id: uuid.UUID
    last_update: datetime
    added_by: uuid.UUID
    date_added: datetime


class CoursesPublic(SQLModel):
    data: list[CoursePublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# Base Class
class InstructorsChecklistBase(SQLModel):
    # Basic information
    instructor_name: str
    site_location: str
    training_start_date: date
    training_course_name: str
    # Candidate levels
    num_level1: int = 0
    num_level2: int = 0
    num_level3: int = 0
    # Attachments and amendments
    attached_diagrams: bool = False
    amendments_required: bool = False
    amendment_details: str | None = None
    amendments_confirmed: bool = False
    # Notes
    notes: str | None = None
    # Checklist items
    ground_anchors_checked: bool = False
    access_egress_small_y_hangs: bool = False
    signage_wide_y_double_protected: bool = False
    all_ppe_checked_and_ready: bool = False
    rig_over_1_5_mtrs: bool = False
    aid_climbing_vertical_horizontal_anchors: bool = False
    knots_in_end_of_ropes: bool = False
    signal_deviation_tools_on_lanyards: bool = False
    double_deviation_exclusion_zone: bool = False
    re_anchor_security_measures: bool = False
    knot_bypass_rescue_kit_and_devices: bool = False
    rope_path_clear: bool = False
    safety_signage: bool = False
    hanging_rigging_checks_complete: bool = False
    adequate_rope_length: bool = False
    platform_checks: bool = False
    first_aid: bool = False
    rope_protection_measures: bool = False


# Properties to receive via API on creation
class InstructorsChecklistCreate(InstructorsChecklistBase):
    instructor_name: str = Field(min_length=1, max_length=100)
    site_location: str = Field(min_length=1, max_length=150)
    training_start_date: date = Field()
    training_course_name: str = Field(min_length=1, max_length=150)
    # All other fields are optional on create but have defaults where applicable
    amendment_details: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=1000)


# Properties to receive via API on update, all are optional
class InstructorsChecklistUpdate(InstructorsChecklistBase):
    instructor_name: str | None = Field(default=None, min_length=1, max_length=100)  # type: ignore
    site_location: str | None = Field(default=None, min_length=1, max_length=150)  # type: ignore
    training_start_date: date | None = Field(default=None)  # type: ignore
    training_course_name: str | None = Field(default=None, min_length=1, max_length=150)  # type: ignore
    amendment_details: str | None = Field(default=None, max_length=500)  # type: ignore
    notes: str | None = Field(default=None, max_length=1000)  # type: ignore


# Database model, database table inferred from class name
class InstructorsChecklist(InstructorsChecklistBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    added_by: uuid.UUID = Field(foreign_key="user.id")
    date_added: date = Field(default_factory=lambda: date.today())
    last_update: date = Field(default_factory=lambda: date.today())

    # Optional: if you want relationships later
    # registrations: List["Registration"] = Relationship(back_populates="checklist")


# Properties to return via API, id is always required
class InstructorsChecklistPublic(InstructorsChecklistBase):
    id: int
    added_by: uuid.UUID
    date_added: date
    last_update: date


# For paginated/list responses
class InstructorsChecklistsPublic(SQLModel):
    data: list[InstructorsChecklistPublic]
    count: int
