from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from models.character_model import CharacterModel
from models.character_item_model import CharacterItemModel
from models.battle_record_model import BattleRecordModel
from schemas.battle_record_schema import BattleRecordSchema
from core import spots
from core.battle_history import RECORDS_KEPT
from models.maps_model import MapModel
from schemas.character_schema import CharacterSchemaCreate, CharacterSchemaResponse, CharacterSchemaPlaceUpdate, CharacterAttributes, CharacterSkillLevels, CharacterParty
from core.party import MAX_COMPANIONS
from core import skills as skill_rules
from core import attributes as rules
from core.deps import get_session
from core.rest import sit_down, stand_up
from core.sprites import list_heads
from core import battle_engine
from core.travel import has_route
from typing import List
from core.inn import rest_cost
from pydantic import BaseModel


router = APIRouter()


class SleepSchema(BaseModel):
    npc: str   # who is asked for the bed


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


# PUT Character skills
"""Saves the level of every skill (all of them, so points can be moved or taken back freely). The points spent cannot
pass what the level gives. Unfinished hunts are abandoned: they hold the old skills"""
@router.put("/{character_id}/skills", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def put_skills(character_id: int, body: CharacterSkillLevels, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    known = {skill.name for skill in character.class_skills} - skill_rules.INNATE
    for name, level in body.levels.items():
        if name not in known or not 0 <= level <= skill_rules.MAX_SKILL_LEVEL:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"'{name}' cannot be set to level {level}")
    if sum(body.levels.values()) > skill_rules.total_skill_points(character.level):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Not enough skill points")
    battle_engine.discard_for(character_id)
    was_sitting = character.sitting
    stand_up(character)   # what was recovered used the old HP Regen
    character.skill_levels = {name: level for name, level in body.levels.items() if level > 0}
    if was_sitting:
        sit_down(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


# PUT Character party
"""The companions of this character's hunts (up to MAX_COMPANIONS other characters). Unfinished hunts are abandoned"""
@router.put("/{character_id}/party", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def put_party(character_id: int, body: CharacterParty, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    members = list(dict.fromkeys(body.members))
    if len(members) > MAX_COMPANIONS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"A party has at most {MAX_COMPANIONS + 1} characters")
    for member_id in members:
        if member_id == character_id or await db.get(CharacterModel, member_id) is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown party member")
    battle_engine.discard_for(character_id)
    character.party = members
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
    battle_engine.discard_for(character_id)
    # out of every party too: the database may give the id to a new character
    for other in (await db.execute(select(CharacterModel))).scalars().unique().all():
        if character_id in (other.party or []):
            other.party = [member for member in other.party if member != character_id]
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
"""Moves the character to another map. Only maps the current one leads to are accepted (core/travel.py)"""
@router.post("/{character_id}/travel", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def post_travel(character_id: int, place: CharacterSchemaPlaceUpdate, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    game_map = await db.get(MapModel, place.map_id)
    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")
    if not await has_route(db, character.current_map_id, game_map.id):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"There is no way from '{character.current_map}' to '{game_map.name}'")
    stand_up(character)   # walking ends the rest
    return await move_character(db, character, game_map)


# POST / DELETE Character sit
"""Sit down: HP comes back while sitting (core/rest.py). A hunt left open is abandoned"""
@router.post("/{character_id}/sit", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def post_sit(character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    battle_engine.discard_for(character_id)
    sit_down(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


"""Sleep in an inn's bed (core/inn.py): pays the price, restores all the HP and wakes up sitting on the bed"""
@router.post("/{character_id}/sleep", status_code=status.HTTP_200_OK, response_model=CharacterSchemaResponse)
async def post_sleep(character_id: int, night: SleepSchema, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    cost = rest_cost(character.current_map_id, night.npc)
    if cost is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="There is no bed here")
    if character.zeny < cost:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"You need {cost}z to sleep")
    battle_engine.discard_for(character_id)
    stand_up(character)
    character.zeny -= cost
    character.hp = character.max_hp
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
    spots.reset(game_map.id)
    await db.commit()
    # a plain refresh leaves the class (sheet, badge) expired, so load the row again with its relationships
    character = await db.get(CharacterModel, character.id, populate_existing=True)
    return character
