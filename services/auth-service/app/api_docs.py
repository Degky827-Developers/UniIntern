"""OpenAPI examples and response metadata. FastAPI's responses parameter is docs-only."""

from pydantic import BaseModel

from .schemas import ErrorResponse

USER_EXAMPLE = {
    "id": "72c186cb-47a8-42cd-98f1-b489f526c926",
    "email": "student@example.com",
    "fullName": "Amina Hassan",
    "role": "student",
    "email_verified": False,
}


def json_response(model: type[BaseModel], description: str, example: dict) -> dict:
    return {
        "model": model,
        "description": description,
        "content": {"application/json": {"example": example}},
    }


def error_response(code: int, message: str, description: str = "") -> dict:
    return json_response(
        ErrorResponse,
        description or message,
        {"error": {"code": code, "message": message}},
    )


def validation_error(field: str) -> dict:
    return error_response(
        422,
        f"{field}: Field required",
        "A required value is missing or invalid. The message identifies the first error.",
    )
