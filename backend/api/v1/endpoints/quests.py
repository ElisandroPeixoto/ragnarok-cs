from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from core.deps import get_session
from core.dialogues import dialogue_for
from core.quests import (QUESTS, advance, bag_counts, current_step, entry_of, is_done, is_ready, new_entry)
from core.settlement import add_exp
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
    dialogue = dialogue_for(character.current_map_id, npc, character.name, character.quests, character.level,
                            bag_counts(character.carried))
    if dialogue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{npc} has nothing to say here")
    return dialogue


async def hand_over(db: AsyncSession, character: CharacterModel, items: dict) -> None:
    """Takes from the bag what a step asked the player to bring"""
    for item_id, (_, need) in items.items():
        for entry in [each for each in character.carried if each.item_id == item_id and each.slot.startswith("bag_")]:
            taken = min(need, entry.amount)
            need -= taken
            if taken == entry.amount:
                await db.delete(entry)
            else:
                entry.amount -= taken
            if not need:
                break


async def equip_novice(db: AsyncSession, character: CharacterModel) -> str | None:
    """The starting weapon and equipment, to the bag. Returns the names of what was handed over"""
    if character.job not in STARTERS:
        return None
    item_id, data = STARTERS[character.job]
    names = []
    if not any(each.item_id == item_id for each in character.carried):   # a quest taken again gives nothing new
        names.append(data["name"])
    await give_starter(db, character, from_quest=True)
    names += await give_gear(db, character)
    return ", ".join(names) or None


"""The pages an NPC says to this character now"""
@router.post("/{character_id}/dialogue", status_code=status.HTTP_200_OK)
async def post_dialogue(character_id: int, talk: Talk, db: AsyncSession = Depends(get_session)):
    return heard(await get_character(db, character_id), talk.npc)


"""The player reached the last page: the dialogue's quest starts, or its current step ends (once). The last step of a
quest finishes it and pays its EXP"""
@router.post("/{character_id}/dialogue/finish", status_code=status.HTTP_200_OK)
async def post_dialogue_finish(character_id: int, talk: Talk, db: AsyncSession = Depends(get_session)):
    character = await get_character(db, character_id)
    dialogue = heard(character, talk.npc)
    quest, action = dialogue["quest"], dialogue["action"]
    received, reward, level_before = None, 0, character.level
    if quest:
        if action == "accept":
            entry = new_entry(character.current_map)
            first = QUESTS[quest]["steps"][0]
            # a quest whose goals are already met where it is offered (Graduation at level 10) ends at once
            if first["target"] == QUESTS[quest]["offer_at"] and "level" in first \
                    and is_ready(first, entry, character.level, bag_counts(character.carried)):
                entry = advance(quest, entry)
        else:
            value = character.quests[quest]
            step = current_step(quest, value)
            await hand_over(db, character, step.get("items", {}))
            if step.get("gives"):
                received = await equip_novice(db, character)
            entry = advance(quest, value)
        character.quests = {**(character.quests or {}), quest: entry}   # a new dict, so the column is saved
        if entry.get("done"):
            reward = QUESTS[quest].get("exp", 0)
            add_exp(character, reward)
        await db.commit()
        await db.refresh(character, ["carried"])
    changed = next((each for each in character.quest_log if each["id"] == quest), None)
    finished = changed is not None and changed["status"] == "completed"
    return {"started": changed if action == "accept" and not finished else None,
            "updated": changed if action == "advance" and not finished else None,
            "completed": changed if finished else None, "received": received, "exp": reward,
            "level_up": character.level if character.level > level_before else None,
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
    if is_done(character.quests, quest_id):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="This quest is already completed")
    character.quests = {key: value for key, value in character.quests.items() if key != quest_id}
    await db.commit()
    return character
