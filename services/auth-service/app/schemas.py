from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserRole(str, Enum):
    STUDENT = "student"
    UNIVERSITY = "university"
    COMPANY = "company"
    ADMIN = "Admin"

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        # Public registration choices only. Schema metadata does not enforce authorization.
        schema = handler.resolve_ref_schema(handler(core_schema))
        schema["enum"] = [cls.STUDENT.value, cls.UNIVERSITY.value, cls.COMPANY.value]
        return schema


TOKEN_EXAMPLE = "replace-with-token-from-email"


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

    email: EmailStr = Field(description="Inbox that will receive the verification link.")
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Include at least one lowercase letter, one uppercase letter and one digit.",
        json_schema_extra={"format": "password", "writeOnly": True},
    )
    full_name: str = Field(
        min_length=1, max_length=255, description="Full name. Cannot contain only whitespace."
    )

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
    email: EmailStr
    full_name: str = Field(description="Trimmed name supplied at registration.")
    role: str = Field(description="Role assigned to this account.")
    email_verified: bool = Field(description="Whether the email address has been confirmed.")


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
                "password": "Secure123",
            }
        }
    )

    email: EmailStr = Field(description="Email address used to register.")
    password: str = Field(
        min_length=1,
        max_length=128,
        description="Current account password.",
        json_schema_extra={"format": "password", "writeOnly": True},
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class LoginUserResponse(RegisteredUserResponse):
    # Login returns both spellings of the same name.
    full_name: str = Field(description="Same value as fullName.")


class LoginResponse(BaseModel):
    user: LoginUserResponse
    authenticated: Literal[True]
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"refresh_token": "replace-with-refresh-token"}}
    )

    refresh_token: str = Field(
        min_length=1,
        max_length=512,
        description="Opaque refresh token returned by login or refresh.",
        json_schema_extra={"writeOnly": True},
    )


class ResendVerificationRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "student@example.com",
            }
        }
    )

    email: EmailStr = Field(description="Address to send a replacement verification link to.")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class VerificationTokenRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": {"token": TOKEN_EXAMPLE}})

    token: str = Field(
        min_length=1,
        max_length=512,
        description="Value of the token parameter from the latest verification link.",
        json_schema_extra={"writeOnly": True},
    )


class ResendVerificationResponse(BaseModel):
    message: str = Field(description="Generic acknowledgement regardless of account status.")


class VerificationStatusResponse(BaseModel):
    valid: bool = Field(description="True for an unused, unexpired token.")
    confirmation_required: bool = Field(description="True when the user can confirm with POST.")


class VerificationResponse(BaseModel):
    verified: Literal[True]
    email: EmailStr = Field(description="Newly verified address.")


class ErrorDetail(BaseModel):
    code: int = Field(description="HTTP status code.")
    message: str = Field(description="Reason for the error or the first validation issue.")


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: Literal["ok", "error"]
    service: str
    database: Literal["ok", "unavailable"]
