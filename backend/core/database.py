from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncEngine
from core.config import settings


_postgres = settings.db_url.startswith("postgresql")
# Supabase's pooler (pgbouncer) does not support prepared statements: turn asyncpg's cache off
engine : AsyncEngine = create_async_engine(
    settings.db_url,
    **({"pool_pre_ping": True, "connect_args": {"statement_cache_size": 0}} if _postgres else {}),
)

Session: AsyncSession = sessionmaker(
    autoflush=False,
    expire_on_commit=False,
    class_=AsyncSession,
    bind=engine
)