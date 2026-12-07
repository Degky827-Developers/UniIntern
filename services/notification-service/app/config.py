from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    postgres_user: str
    postgres_password: str
    postgres_host: str = "postgres"
    database_name: str
    service_name: str = "notification-service"


settings = Settings()
