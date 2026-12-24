import uuid
from datetime import date, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

T = TypeVar("T")


def _strip_required(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("must not be empty or whitespace")
    return stripped


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int


class UniversityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=2, max_length=50)

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)


class UniversityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    code: str | None = Field(default=None, min_length=2, max_length=50)
    is_active: bool | None = None

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class UniversityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    code: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class DepartmentCreate(BaseModel):
    university_id: uuid.UUID
    name: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=2, max_length=50)

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    code: str | None = Field(default=None, min_length=2, max_length=50)
    is_active: bool | None = None

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    name: str
    code: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProgramCreate(BaseModel):
    university_id: uuid.UUID
    department_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    name: str = Field(min_length=2, max_length=255)
    code: str = Field(min_length=2, max_length=50)
    start_date: date
    end_date: date
    duration_weeks: int = Field(gt=0, le=104)
    rules: str | None = Field(default=None, max_length=5000)

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("rules")
    @classmethod
    def validate_rules(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @model_validator(mode="after")
    def validate_dates(self) -> "ProgramCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class ProgramUpdate(BaseModel):
    department_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=2, max_length=255)
    code: str | None = Field(default=None, min_length=2, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    duration_weeks: int | None = Field(default=None, gt=0, le=104)
    rules: str | None = Field(default=None, max_length=5000)
    is_active: bool | None = None

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None

    @field_validator("rules")
    @classmethod
    def validate_rules(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @model_validator(mode="after")
    def validate_dates(self) -> "ProgramUpdate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date <= self.start_date
        ):
            raise ValueError("end_date must be after start_date")
        return self


class ProgramOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    department_id: uuid.UUID | None
    academic_year_id: uuid.UUID | None
    name: str
    code: str
    start_date: date
    end_date: date
    duration_weeks: int
    rules: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AcademicYearCreate(BaseModel):
    university_id: uuid.UUID
    name: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=2, max_length=50)
    start_date: date
    end_date: date
    is_current: bool = False

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)

    @model_validator(mode="after")
    def validate_dates(self) -> "AcademicYearCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class AcademicYearUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    code: str | None = Field(default=None, min_length=2, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    is_active: bool | None = None

    @field_validator("name", "code")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None

    @model_validator(mode="after")
    def validate_dates(self) -> "AcademicYearUpdate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date <= self.start_date
        ):
            raise ValueError("end_date must be after start_date")
        return self


class AcademicYearOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    name: str
    code: str
    start_date: date
    end_date: date
    is_current: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BankDetailsUpdate(BaseModel):
    bank_name: str = Field(min_length=2, max_length=150)
    account_holder: str = Field(min_length=2, max_length=255)
    account_number: str = Field(min_length=4, max_length=34)

    @field_validator("bank_name", "account_holder", "account_number")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)


class BankDetailsOut(BaseModel):
    bank_name: str | None = None
    account_holder: str | None = None
    masked_account_number: str | None = None


class StudentProfileUpdate(BaseModel):
    department_id: uuid.UUID | None = None
    year: int | None = Field(default=None, ge=1, le=10)
    gpa: float | None = None
    is_academic_verified: bool | None = None
    phone: str | None = Field(default=None, max_length=32)
    skills: list[str] | None = None
    cv_url: str | None = Field(default=None, max_length=500)

    @field_validator("phone", "cv_url")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item.strip() for item in value if item.strip()]


class StudentAcademicRecordUpdate(BaseModel):
    department_id: uuid.UUID | None = None
    year: int | None = Field(default=None, ge=1, le=10)
    gpa: float | None = Field(default=None, ge=0.0, le=4.0)
    is_academic_verified: bool | None = None


class StudentProfileOut(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    department_id: uuid.UUID | None
    year: int | None
    gpa: float | None
    is_academic_verified: bool
    phone: str | None
    skills: list[str]
    cv_url: str | None
    bank_details: BankDetailsOut
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AnnouncementCreate(BaseModel):
    university_id: uuid.UUID
    department_id: uuid.UUID | None = None
    program_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    title: str = Field(min_length=3, max_length=255)
    content: str = Field(min_length=3, max_length=10000)
    is_published: bool = True
    expires_at: datetime | None = None

    @field_validator("title", "content")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        return _strip_required(value)


class AnnouncementUpdate(BaseModel):
    department_id: uuid.UUID | None = None
    program_id: uuid.UUID | None = None
    academic_year_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=3, max_length=255)
    content: str | None = Field(default=None, min_length=3, max_length=10000)
    is_published: bool | None = None
    expires_at: datetime | None = None
    is_active: bool | None = None

    @field_validator("title", "content")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class AnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    department_id: uuid.UUID | None
    program_id: uuid.UUID | None
    academic_year_id: uuid.UUID | None
    title: str
    content: str
    published_by: uuid.UUID
    is_published: bool
    published_at: datetime | None
    expires_at: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

