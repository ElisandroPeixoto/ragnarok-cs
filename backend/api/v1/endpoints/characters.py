from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from models.character_model import CharacterModel
from models.character_item_model import CharacterItemModel
from models.battle_record_model import BattleRecordModel
from schemas.battle_record_schema import BattleRecordSchema
from core.battle_history import RECORDS_KEPT
from models.maps_model import MapModel
from schemas.character_schema import CharacterSchemaCreate, CharacterSchemaResponse, CharacterSchemaPlaceUpdate, CharacterAttributes
from core import attributes as rules
from core.deps import get_session
from core.rest import sit_down, stand_up
from core.sprites import list_heads
from core.starter import give_starter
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

    new_character.hp = rules.max_hp(1, rules.MIN_ATTRIBUTE)
    db.add(new_character)
    await db.flush()
    await db.refresh(new_character)
    await give_starter(db, new_character)   # the Novice starts with the knife equipped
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


# PUT Character attributes
"""Saves the six attributes (all of them, so points can be moved or taken back freely). The total spent cannot pass
what the level gives. Unfinished hunts are abandoned: they hold the old numbers"""
@router.put("/{character_id}/attributes", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def put_attributes(character_id: int, body: CharacterAttributes, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    values = body.model_dump(by_alias=True)
    if rules.spent_points(values) > rules.total_points(character.level):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Not enough attribute points")
    battle_engine.discard_for(character_id)
    was_sitting = character.sitting
    stand_up(character)   # what was recovered used the old HP Regen
    for name, value in values.items():
        setattr(character, f"stat_{name}", value)
    character.hp = min(character.hp, character.max_hp)
    if was_sitting:
        sit_down(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


# DELETE Character
"""Delete a character by ID"""
@router.delete("/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")

    await db.execute(delete(CharacterItemModel).where(CharacterItemModel.character_id == character_id))
    await db.execute(delete(BattleRecordModel).where(BattleRecordModel.character_id == character_id))
    await db.delete(character)
    await db.commit()


# GET Character battles
"""The character's last RECORDS_KEPT hunts, newest first, with their numbers and logs"""
@router.get("/{character_id}/battles", response_model=List[BattleRecordSchema])
async def get_battles(character_id: int, db: AsyncSession = Depends(get_session)):
    if await db.get(CharacterModel, character_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    result = await db.execute(select(BattleRecordModel).where(BattleRecordModel.character_id == character_id)
                              .order_by(BattleRecordModel.id.desc()).limit(RECORDS_KEPT))
    return result.scalars().all()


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
