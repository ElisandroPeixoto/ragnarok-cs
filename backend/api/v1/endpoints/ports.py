"""The port: where the Sailor sails and what it costs"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from models.character_model import CharacterModel
from models.maps_model import MapModel
from schemas.character_schema import CharacterSchemaResponse
from core import spots
from core.deps import get_session
from core.rest import stand_up
from core.ports import PORT_DESTINATIONS, BOAT_IMAGE
from pydantic import BaseModel

router = APIRouter()


class SailSchema(BaseModel):
    character_id: int
    destination: str


"""The destinations with their fares and the boat's picture"""
@router.get("/")
async def get_port():
    return {"boat_image": BOAT_IMAGE,
            "destinations": [{**destination, "open": destination["map_id"] is not None}
                             for destination in PORT_DESTINATIONS]}


"""Pays the fare and moves the character to the destination's map"""
@router.post("/sail")
async def sail(body: SailSchema, db: AsyncSession = Depends(get_session)):
    destination = next((d for d in PORT_DESTINATIONS if d["name"] == body.destination), None)
    if destination is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown destination")
    if destination["map_id"] is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"{destination['name']} is not open yet")
    character = await db.get(CharacterModel, body.character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    if character.current_map_id not in {d["map_id"] for d in PORT_DESTINATIONS if d["map_id"]}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="There is no boat here")
    if character.current_map_id == destination["map_id"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already there")
    game_map = await db.get(MapModel, destination["map_id"])
    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")
    if character.zeny < destination["cost"]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Not enough zeny")
    stand_up(character)
    character.zeny -= destination["cost"]
    character.current_map, character.current_map_id = game_map.name, game_map.id
    spots.reset(game_map.id)
    await db.commit()
    character = await db.get(CharacterModel, character.id, populate_existing=True)
    return {"character": CharacterSchemaResponse.model_validate(character)}
