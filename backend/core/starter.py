"""The starting weapons (docs/inventario.md): the Novice Knife, the Basic Sword and the Basic Rod. A Novice is created
with nothing (the knife will come from the Weapon Maintainer, in the sequence of the First Steps quest); a Swordman and
a Mage are given theirs. Each is worth 0 zeny, can be unequipped but never sold or destroyed, and only its class can equip it. A hunt needs a weapon
equipped."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_item_model import CharacterItemModel
from models.character_model import CharacterModel
from models.items_model import ItemModel
from core.inventory import give_item
from core.inventory_rules import EQUIP_SLOTS, is_usable_weapon, free_bag_slot
from core.equipment import NOVICE_GEAR, bonus_lines

STARTER_JOB = "Novice"
STARTER_ITEM_ID = "novice_knife"
STARTER_SLOT = "right_hand"
# class -> (item id, catalogue entry); seed_data.py uses the entries too
STARTERS = {
    STARTER_JOB: (STARTER_ITEM_ID, {
        "name": "Novice Knife", "type": "Dagger", "job": STARTER_JOB, "drop_rate": 0, "sell_price": 0,
        "description": "A plain knife handed to every adventurer on the first day. Only a Novice can wield it.",
    }),
    "Swordman": ("basic_sword", {
        "name": "Basic Sword", "type": "Sword", "job": "Swordman", "drop_rate": 0, "sell_price": 0,
        "description": "The first blade of a Swordman. Only a Swordman can wield it.",
    }),
    "Mage": ("basic_rod", {
        "name": "Basic Rod", "type": "Rod", "job": "Mage", "drop_rate": 0, "sell_price": 0,
        "description": "The first rod of a Mage. Only a Mage can wield it.",
    }),
}
STARTER_ITEM_IDS = {item_id for item_id, _ in STARTERS.values()}


def can_equip(item: ItemModel, job: str) -> bool:
    """Whether a character of this class may equip the item (items without a class are for everyone)"""
    return item.job is None or item.job == job


async def has_weapon(db: AsyncSession, character: CharacterModel) -> bool:
    """A weapon the character's class can use, in one of the hands"""
    entries = (await db.execute(select(CharacterItemModel)
                                .where(CharacterItemModel.character_id == character.id))).scalars().all()
    return any(is_usable_weapon(entry.slot, entry.item.type, entry.item.job, character.job) for entry in entries)


async def starter_item(db: AsyncSession, job: str) -> ItemModel:
    """The weapon's catalogue row, created when the database does not have it yet (a deploy does not re-seed)"""
    item_id, data = STARTERS[job]
    item = await db.get(ItemModel, item_id)
    if item is None:
        folder = f"items/{item_id}"
        item = ItemModel(id=item_id, icon=f"{folder}/icon.png", collection=f"{folder}/collection.png", **data)
        db.add(item)
        await db.flush()
    return item


async def give_starter(db: AsyncSession, character: CharacterModel, class_changed: bool = False,
                       from_quest: bool = False) -> None:
    """Gives the character the starting weapon of its class, if it has one (a Novice only gets it from the quest). A new weapon (or a class change) also
    equips it when the hands hold nothing the class can use; an unusable weapon in the way goes to the bag."""
    if character.job not in STARTERS or (character.job == STARTER_JOB and not from_quest):
        return
    item = await starter_item(db, character.job)
    entries = (await db.execute(select(CharacterItemModel)
                                .where(CharacterItemModel.character_id == character.id))).scalars().all()
    owned = next((entry for entry in entries if entry.item_id == item.id), None)
    if owned is not None and not class_changed:
        return
    if await has_weapon(db, character):
        if owned is None:
            await give_item(db, character.id, item, 1)
        return
    held = next((entry for entry in entries if entry.slot == STARTER_SLOT), None)
    if held is not None:
        occupied = {entry.slot for entry in entries}
        slot = free_bag_slot(occupied, held.item.type)
        if slot is None:   # no room to put the other weapon away
            if owned is None:
                await give_item(db, character.id, item, 1)
            return
        held.slot = slot
        await db.flush()
    if owned is None:
        db.add(CharacterItemModel(character_id=character.id, item_id=item.id, slot=STARTER_SLOT, amount=1))
    else:
        owned.slot = STARTER_SLOT
    await db.flush()


async def unequip_forbidden(db: AsyncSession, character: CharacterModel) -> None:
    """After a class change: what the new class cannot wear goes to the bag (weapons are give_starter's business)"""
    entries = (await db.execute(select(CharacterItemModel)
                                .where(CharacterItemModel.character_id == character.id))).scalars().all()
    occupied = {entry.slot for entry in entries}
    for entry in entries:
        if entry.slot in EQUIP_SLOTS and not entry.slot.endswith("_hand") and not can_equip(entry.item, character.job):
            slot = free_bag_slot(occupied, entry.item.type)
            if slot:
                entry.slot = slot
                occupied.add(slot)
    await db.flush()


async def give_gear(db: AsyncSession, character: CharacterModel) -> list[str]:
    """The Novice's first set (core/equipment.py): each piece the character does not carry yet, equipped when its slot
    is free. Returns the names of what was handed over; other classes get nothing"""
    if character.job != STARTER_JOB:
        return []
    entries = (await db.execute(select(CharacterItemModel)
                                .where(CharacterItemModel.character_id == character.id))).scalars().all()
    owned, occupied = {entry.item_id for entry in entries}, {entry.slot for entry in entries}
    given = []
    for item_id, data in NOVICE_GEAR.items():
        if item_id in owned:
            continue
        item = await db.get(ItemModel, item_id)
        if item is None:   # a database seeded before these items
            folder = f"items/{item_id}"
            item = ItemModel(id=item_id, icon=f"{folder}/icon.png", collection=f"{folder}/collection.png", **data)
            db.add(item)
            await db.flush()
        slot = next((slot for slot, types in EQUIP_SLOTS.items() if item.type in types and slot not in occupied),
                    None) or free_bag_slot(occupied, item.type)
        if slot is None:   # bag full: the NPC can be asked again
            continue
        db.add(CharacterItemModel(character_id=character.id, item_id=item.id, slot=slot, amount=1))
        occupied.add(slot)
        given.append(item.name)
    await db.flush()
    return given


async def split_bonus_from_descriptions(db: AsyncSession) -> None:
    """Gear created when its description still ended with the bonus: the bonus is listed apart now"""
    for item_id in NOVICE_GEAR:
        item = await db.get(ItemModel, item_id)
        for line in bonus_lines(item_id):
            if item is not None and item.description.endswith(f" {line}."):
                item.description = item.description.removesuffix(f" {line}.")
    await db.commit()


async def give_starters(db: AsyncSession) -> None:
    """At startup: characters who do not have their class's weapon yet get it"""
    for character in (await db.execute(select(CharacterModel)
                                       .where(CharacterModel.job.in_(STARTERS)))).scalars().all():
        await give_starter(db, character)
    await db.commit()
