from pathlib import Path
from pydantic_settings import BaseSettings
from sqlalchemy.orm import DeclarativeBase


class Settings(BaseSettings):
    """Application settings"""
    DEBUG: bool = True
    DB_URL_DEV: str = "sqlite+aiosqlite:///./ragnarokcs.db"
    DB_URL_PROD: str = ""
    # Hosted databases (Render, Supabase) hand out one DATABASE_URL; it wins over DEBUG/DB_URL_*
    DATABASE_URL: str = ""
    # password of the management panel: an environment variable on the host, backend/.env in development.
    # Empty = the management API refuses every request
    ADMIN_PASSWORD: str = ""
    algorith: str = "HS256"
    acess_token_expire_minutes: int = 60
    API_V1_STR: str = "/api/v1"

    @property
    def db_url(self) -> str:
        """Return the appropriate database URL based on the environment"""
        url = self.DATABASE_URL.strip().strip("\"'").strip()   # pasted values often carry spaces or quotes
        if url:
            # providers give "postgres://" or "postgresql://"; SQLAlchemy needs the asyncpg driver
            for prefix in ("postgres://", "postgresql://"):
                if url.startswith(prefix):
                    return "postgresql+asyncpg://" + url[len(prefix):]
            return url
        chosen = self.DB_URL_DEV if self.DEBUG else self.DB_URL_PROD
        if not chosen:
            raise RuntimeError("No database configured: set DATABASE_URL (e.g. the Supabase Session pooler string)")
        return chosen

    class Config:
        env_file = Path(__file__).resolve().parents[1] / ".env"   # backend/.env, from any working directory
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()  # noqa


class DBBaseModel(DeclarativeBase):
    """Base model for all database models"""
    pass
