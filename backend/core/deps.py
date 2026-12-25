import asyncio
import secrets
from urllib.parse import unquote
from fastapi import Header, HTTPException, status
from core.config import settings
from core.database import Session


async def get_session():
    async with Session() as session:
        yield session


async def require_admin(x_admin_password: str = Header(default="")) -> None:
    """Guards the management API with ADMIN_PASSWORD. The panel sends the password URL-encoded, because a header
    cannot carry every character."""
    if not settings.ADMIN_PASSWORD:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "The management password is not configured: set ADMIN_PASSWORD on the server")
    if not secrets.compare_digest(unquote(x_admin_password).encode(), settings.ADMIN_PASSWORD.encode()):
        await asyncio.sleep(1)   # slows down guessing
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong password")
