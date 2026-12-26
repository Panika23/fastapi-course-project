import secrets

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    upload_dir: str = "uploads"
    app_secret_key: str = Field(
        default_factory=lambda: secrets.token_urlsafe(48), min_length=32
    )
    access_token_expire_minutes: int = 30
    database_url: str = "sqlite+aiosqlite:///tasks.db"


settings = Settings(_env_file=".env")
