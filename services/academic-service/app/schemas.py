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
