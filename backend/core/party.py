"""The party (docs/party.md): the other characters that join the one in use in its hunts. They are kept in
`characters.party` (ids); they fight in battle and follow the leader on the map (client only)."""
from sqlalchemy.ext.asyncio import AsyncSession
from models.character_model import CharacterModel

MAX_COMPANIONS = 4   # a party has up to 5, the character in use included


async def companions(db: AsyncSession, leader: CharacterModel) -> list[CharacterModel]:
    """The party's other characters that still exist, in the order they were added"""
    found = []
    for member_id in (leader.party or [])[:MAX_COMPANIONS]:
        member = await db.get(CharacterModel, member_id)
        if member is not None and member.id != leader.id:
            found.append(member)
    return found


async def party_size(db: AsyncSession, leader: CharacterModel) -> int:
    """How many would fight: the leader and the companions able to"""
    return 1 + sum(can_fight(member) for member in await companions(db, leader))


def can_fight(character: CharacterModel) -> bool:
    """A companion without a weapon or without HP stays out of the hunt"""
    return character.armed and character.hp_now > 0
