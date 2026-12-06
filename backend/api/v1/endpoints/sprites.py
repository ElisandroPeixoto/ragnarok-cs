"""Sprite sheet descriptions for the client's animations (core/sprites.py)"""
from fastapi import APIRouter, HTTPException, Response, status
from core.sprites import get_sheet

router = APIRouter()


"""The JSON of a sprite sheet (frame size, anchor, clips). The management panel can replace it, so it is cached briefly"""
@router.get("/{name}")
async def get_sprite_sheet(name: str, response: Response):
    sheet = get_sheet(name)
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sprite sheet not found")
    response.headers["Cache-Control"] = "public, max-age=300"
    return sheet
