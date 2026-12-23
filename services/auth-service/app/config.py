from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_host: str = "postgres"
    database_name: str
    service_name: str = "auth-service"
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    verification_expire_minutes: int = Field(
        default=10,
        validation_alias="VERIFICATION_EXPIRE_MINUTES",
    )
    verification_resend_seconds: int = Field(
        default=60,
        validation_alias="VERIFICATION_RESEND_SECONDS",
    )
    smtp_host: str = Field(default="mailhog", validation_alias="SMTP_HOST")
    smtp_port: int = Field(default=1025, validation_alias="SMTP_PORT")
    smtp_from: str = Field(
        default="noreply@uniintern.local",
        validation_alias="SMTP_FROM",
    )
    email_verification_base_url: str = Field(
        default="http://localhost:8001/verify-email",
        validation_alias="EMAIL_VERIFICATION_BASE_URL",
    )
    jwt_secret: str = Field(validation_alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=30, validation_alias="JWT_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(
        default=30,
        validation_alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )
    seed_admin_email: str | None = Field(
        default=None,
        validation_alias="SEED_ADMIN_EMAIL",
    )
    seed_admin_password: str | None = Field(
        default=None,
        validation_alias="SEED_ADMIN_PASSWORD",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
