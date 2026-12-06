import secrets
from fastapi import Header, HTTPException, status
from core.config import settings
from core.database import Session


async def get_session():
    async with Session() as session:
        yield session


async def require_admin(x_admin_token: str = Header(default="")) -> None:
    """Guards the management API. With no ADMIN_TOKEN configured (local development) it lets everything through."""
    if settings.ADMIN_TOKEN and not secrets.compare_digest(x_admin_token, settings.ADMIN_TOKEN):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing admin token")
