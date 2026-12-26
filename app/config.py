from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///tasks.db"


settings = Settings(_env_file=".env")
