"""The Novice's starting weapon (docs/inventario.md): given to every new character, worth 0 zeny, can be unequipped
but never sold or destroyed, and only a Novice can equip it. A hunt needs a weapon equipped."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_item_model import CharacterItemModel
from models.character_model import CharacterModel
from models.items_model import ItemModel
from core.inventory import give_item
from core.inventory_rules import EQUIP_SLOTS, WEAPON_TYPES

STARTER_JOB = "Novice"
STARTER_ITEM_ID = "novice_knife"
# the catalogue entry (seed_data.py uses it too)
STARTER_ITEM = {
    "name": "Novice Knife", "type": "Dagger", "job": STARTER_JOB, "drop_rate": 0, "sell_price": 0,
    "description": "A plain knife handed to every adventurer on the first day. Only a Novice can wield it.",
}
STARTER_SLOT = "right_hand"
WEAPON_SLOTS = [slot for slot, types in EQUIP_SLOTS.items() if types & WEAPON_TYPES]


def can_equip(item: ItemModel, job: str) -> bool:
    """Whether a character of this class may equip the item (items without a class are for everyone)"""
    return item.job is None or item.job == job


async def has_weapon(db: AsyncSession, character: CharacterModel) -> bool:
    """A weapon the character's class can use, in one of the hands"""
    entries = (await db.execute(select(CharacterItemModel).where(
        CharacterItemModel.character_id == character.id, CharacterItemModel.slot.in_(WEAPON_SLOTS)))).scalars().all()
    return any(entry.item.type in WEAPON_TYPES and can_equip(entry.item, character.job) for entry in entries)


async def starter_item(db: AsyncSession) -> ItemModel:
    """The knife's catalogue row, created when the database does not have it yet (a deploy does not re-seed)"""
    item = await db.get(ItemModel, STARTER_ITEM_ID)
    if item is None:
        folder = f"items/{STARTER_ITEM_ID}"
        item = ItemModel(id=STARTER_ITEM_ID, icon=f"{folder}/icon.png", collection=f"{folder}/collection.png",
                         **STARTER_ITEM)
        db.add(item)
        await db.flush()
    return item


async def give_starter(db: AsyncSession, character: CharacterModel) -> None:
    """Gives a Novice the knife if they do not own one: equipped when the hands hold no weapon, else in the bag"""
    if character.job != STARTER_JOB:
        return
    item = await starter_item(db)
    entries = (await db.execute(select(CharacterItemModel)
                                .where(CharacterItemModel.character_id == character.id))).scalars().all()
    if any(entry.item_id == item.id for entry in entries):
        return
    if not await has_weapon(db, character) and all(entry.slot != STARTER_SLOT for entry in entries):
        db.add(CharacterItemModel(character_id=character.id, item_id=item.id, slot=STARTER_SLOT, amount=1))
        await db.flush()
    else:
        await give_item(db, character.id, item, 1)


async def give_starters(db: AsyncSession) -> None:
    """At startup: characters created before the knife existed get it too"""
    for character in (await db.execute(select(CharacterModel)
                                       .where(CharacterModel.job == STARTER_JOB))).scalars().all():
        await give_starter(db, character)
    await db.commit()
