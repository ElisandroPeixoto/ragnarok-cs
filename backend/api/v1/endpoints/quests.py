from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from core.deps import get_session
from core.dialogues import dialogue_for
from core.quests import ACTIVE, quest_log
from models.character_model import CharacterModel

router = APIRouter()


class Talk(BaseModel):
    npc: str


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


"""The player reached the last page: the dialogue's quest starts (once)"""
@router.post("/{character_id}/dialogue/finish", status_code=status.HTTP_200_OK)
async def post_dialogue_finish(character_id: int, talk: Talk, db: AsyncSession = Depends(get_session)):
    character = await get_character(db, character_id)
    quest = heard(character, talk.npc)["quest"]
    if quest:
        character.quests = {**(character.quests or {}), quest: ACTIVE}   # a new dict, so the column is saved
        await db.commit()
    return {"started": quest_log({quest: ACTIVE})[0] if quest else None}


"""The character's quests"""
@router.get("/{character_id}/quests", status_code=status.HTTP_200_OK)
async def get_quests(character_id: int, db: AsyncSession = Depends(get_session)):
    return quest_log((await get_character(db, character_id)).quests)
