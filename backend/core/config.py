from pydantic_settings import BaseSettings
from sqlalchemy.orm import DeclarativeBase


class Settings(BaseSettings):
    """Application settings"""
    DEBUG: bool = True
    DB_URL_DEV: str = "sqlite+aiosqlite:///./ragnarokcs.db"
    DB_URL_PROD: str = ""
    # Hosted databases (Render, Supabase) hand out one DATABASE_URL; it wins over DEBUG/DB_URL_*
    DATABASE_URL: str = ""
    # management API token; empty = no authentication (local development)
    ADMIN_TOKEN: str = ""
    algorith: str = "HS256"
    acess_token_expire_minutes: int = 60
    API_V1_STR: str = "/api/v1"

    @property
    def db_url(self) -> str:
        """Return the appropriate database URL based on the environment"""
        if self.DATABASE_URL:
            url = self.DATABASE_URL
            # providers give "postgres://" or "postgresql://"; SQLAlchemy needs the asyncpg driver
            for prefix in ("postgres://", "postgresql://"):
                if url.startswith(prefix):
                    return "postgresql+asyncpg://" + url[len(prefix):]
            return url
        return self.DB_URL_DEV if self.DEBUG else self.DB_URL_PROD

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()  # noqa


class DBBaseModel(DeclarativeBase):
    """Base model for all database models"""
    pass
