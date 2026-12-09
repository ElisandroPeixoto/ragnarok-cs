from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from models.character_model import CharacterModel
from models.character_item_model import CharacterItemModel
from models.maps_model import MapModel
from schemas.character_schema import CharacterSchemaCreate, CharacterSchemaResponse, CharacterSchemaPlaceUpdate
from core.deps import get_session
from core.rest import sit_down, stand_up
from core.sprites import list_heads
from core import battle_engine
from core.travel import route_seconds, start_trip, finish_trip, cancel_trip, TRIPS
from typing import List


router = APIRouter()


# POST Character
"""Create a new character"""
@router.post("/", status_code=status.HTTP_201_CREATED, response_model=CharacterSchemaResponse)
async def post_character(character: CharacterSchemaCreate, db: AsyncSession = Depends(get_session)):
    if character.hair not in list_heads(character.gender):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"There is no hair {character.hair} for a {character.gender} character")
    new_character : CharacterModel = CharacterModel(
        name=character.name, gender=character.gender, hair=character.hair
    )

    db.add(new_character)
    await db.commit()

    return await db.get(CharacterModel, new_character.id, populate_existing=True)


# GET Character
"""Retrieve all the characters"""
@router.get("/", status_code=status.HTTP_200_OK, response_model=List[CharacterSchemaResponse])
async def get_characters(db: AsyncSession = Depends(get_session)):
    async with db as session:
        query = select(CharacterModel)
        result = await session.execute(query)
        characters: List[CharacterModel] = result.scalars().unique().all()  # noqa

        return characters


# GET Character by ID
@router.get("/{character_id}", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def get_character_by_id(character_id: int, db: AsyncSession = Depends(get_session)):
    async with db as session:
        query = select(CharacterModel).where(CharacterModel.id == character_id)  # noqa
        result = await session.execute(query)
        character: CharacterModel | None = result.scalars().unique().one_or_none()

        if character is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )

        return character


# DELETE Character
"""Delete a character by ID"""
@router.delete("/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    await db.execute(delete(CharacterItemModel).where(CharacterItemModel.character_id == character_id))
    await db.delete(character)
    await db.commit()


# POST Character travel
"""Starts a trip to another map. Only maps the current one leads to are accepted (core/travel.py). A route with no
walking (a building) moves the character at once; any other takes `seconds`, after which the client calls
POST .../travel/arrive. Returns {"seconds", "arrived", "character"}"""
@router.post("/{character_id}/travel", status_code=status.HTTP_200_OK)
async def post_travel(character_id: int, place: CharacterSchemaPlaceUpdate, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    game_map = await db.get(MapModel, place.map_id)
    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")
    seconds = await route_seconds(db, character.current_map_id, game_map.id)
    if seconds is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"There is no way from '{character.current_map}' to '{game_map.name}'")
    stand_up(character)   # walking ends the rest
    if seconds > 0:
        await db.commit()
        character = await db.get(CharacterModel, character.id, populate_existing=True)
        start_trip(character.id, game_map.id, seconds)
        return {"seconds": seconds, "arrived": False, "character": CharacterSchemaResponse.model_validate(character)}
    cancel_trip(character.id)
    return {"seconds": 0, "arrived": True,
            "character": CharacterSchemaResponse.model_validate(await move_character(db, character, game_map))}


# POST Character travel arrive
"""The walk is over: puts the character on the map he was walking to (409 if the time has not passed yet)"""
@router.post("/{character_id}/travel/arrive", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def post_travel_arrive(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    if character_id not in TRIPS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The character is not travelling")
    destination = finish_trip(character_id)
    if destination is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The walk is not over yet")
    return await move_character(db, character, await db.get(MapModel, destination))


# DELETE Character travel
"""The Stop button: the character stays where he is"""
@router.delete("/{character_id}/travel", status_code=status.HTTP_204_NO_CONTENT)
async def delete_travel(character_id: int):
    cancel_trip(character_id)


# POST / DELETE Character sit
"""Sit down: HP comes back while sitting (core/rest.py). Not while walking; a hunt left open is abandoned"""
@router.post("/{character_id}/sit", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def post_sit(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    if character_id in TRIPS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Stop walking before sitting down")
    battle_engine.discard_for(character_id)
    sit_down(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


"""Stand up, keeping the HP recovered"""
@router.delete("/{character_id}/sit", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def delete_sit(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    stand_up(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


async def move_character(db: AsyncSession, character: CharacterModel, game_map: MapModel) -> CharacterModel:
    character.current_map = game_map.name
    character.current_map_id = game_map.id
    await db.commit()
    # a plain refresh leaves the class (sheet, badge) expired, so load the row again with its relationships
    character = await db.get(CharacterModel, character.id, populate_existing=True)
    return character
