from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from core.deps import get_session
from core.dialogues import DIALOGUES, dialogue_for
from core.quests import entry_of, new_entry, quest_log, step_of
from core.starter import STARTERS, give_gear, give_starter
from models.character_model import CharacterModel
from schemas.character_schema import CharacterSchemaResponse

router = APIRouter()


class Talk(BaseModel):
    npc: str


class Pin(BaseModel):
    pinned: bool


async def get_character(db: AsyncSession, character_id: int) -> CharacterModel:
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    return character


def heard(character: CharacterModel, npc: str) -> dict:
    """Only an NPC of the map the character is on can be talked to"""
    dialogue = dialogue_for(character.current_map_id, npc, character.name, character.quests)
    if dialogue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{npc} has nothing to say here")
    return dialogue


"""The pages an NPC says to this character now"""
@router.post("/{character_id}/dialogue", status_code=status.HTTP_200_OK)
async def post_dialogue(character_id: int, talk: Talk, db: AsyncSession = Depends(get_session)):
    return heard(await get_character(db, character_id), talk.npc)


"""The player reached the last page: the dialogue's quest starts, or moves on to its next step (once)"""
@router.post("/{character_id}/dialogue/finish", status_code=status.HTTP_200_OK)
async def post_dialogue_finish(character_id: int, talk: Talk, db: AsyncSession = Depends(get_session)):
    character = await get_character(db, character_id)
    quest = heard(character, talk.npc)["quest"]
    updated = quest in (character.quests or {})
    if quest:
        value = character.quests[quest] if updated else None
        entry = ({**entry_of(value), "step": step_of(quest, value) + 1} if updated
                 else new_entry(character.current_map))
        # a new dict, so the column is saved
        character.quests = {**(character.quests or {}), quest: entry}
    received = None
    if quest and DIALOGUES[(character.current_map_id, talk.npc)].get("gives_weapon") and character.job in STARTERS:
        item_id, data = STARTERS[character.job]
        names = []
        if not any(each.item_id == item_id for each in character.carried):   # a quest taken again gives nothing new
            names.append(data["name"])
        await give_starter(db, character, from_quest=True)
        names += await give_gear(db, character)
        received = ", ".join(names) or None
    if quest:
        await db.commit()
        await db.refresh(character, ["carried"])
    changed = next((each for each in character.quest_log if each["id"] == quest), None)
    return {"started": None if updated else changed, "updated": changed if updated else None, "received": received,
            "character": CharacterSchemaResponse.model_validate(character)}


def has_quest(character: CharacterModel, quest_id: str) -> None:
    if quest_id not in (character.quests or {}):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="You do not have this quest")


"""Pins a quest to the map screen, or takes it off"""
@router.put("/{character_id}/quests/{quest_id}", response_model=CharacterSchemaResponse)
async def put_quest(character_id: int, quest_id: str, pin: Pin, db: AsyncSession = Depends(get_session)):
    character = await get_character(db, character_id)
    has_quest(character, quest_id)
    entry = {**entry_of(character.quests[quest_id]), "pinned": pin.pinned}
    character.quests = {**character.quests, quest_id: entry}
    await db.commit()
    return character


"""Gives a quest up: it is removed, and its NPC offers it again"""
@router.delete("/{character_id}/quests/{quest_id}", response_model=CharacterSchemaResponse)
async def delete_quest(character_id: int, quest_id: str, db: AsyncSession = Depends(get_session)):
    character = await get_character(db, character_id)
    has_quest(character, quest_id)
    character.quests = {key: value for key, value in character.quests.items() if key != quest_id}
    await db.commit()
    return character
