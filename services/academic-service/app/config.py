from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_host: str = "postgres"
    database_name: str
    service_name: str = "academic-service"
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    jwt_secret: str | None = Field(default=None, validation_alias="JWT_SECRET")
    bank_encryption_key: str | None = Field(
        default=None, validation_alias="BANK_ENCRYPTION_KEY"
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
