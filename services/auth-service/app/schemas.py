from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator



class UserRole(str, Enum):
    STUDENT = "student"
    UNIVERSITY = "university"
    COMPANY = "company"
    ADMIN = "Admin"


class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
                "password": "Secure123",
                "full_name": "Amina Hassan",
            }
        }
    )

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @model_validator(mode="after")
    def validate_name_and_password(self) -> "RegisterRequest":
        if not self.full_name.strip():
            raise ValueError("full_name is required")

        if not any(character.islower() for character in self.password):
            raise ValueError("password must contain a lowercase letter")
        if not any(character.isupper() for character in self.password):
            raise ValueError("password must contain an uppercase letter")
        if not any(character.isdigit() for character in self.password):
            raise ValueError("password must contain a digit")
        return self

    @property
    def resolved_full_name(self) -> str:
        return self.full_name.strip()


class RegisteredUserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    email_verified: bool


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
                "password": "Secure123",
            }
        }
    )

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class LoginUserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    email_verified: bool


class LoginResponse(BaseModel):
    user: LoginUserResponse
    authenticated: bool = True


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
            }
        }
    )

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class VerificationTokenRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)
