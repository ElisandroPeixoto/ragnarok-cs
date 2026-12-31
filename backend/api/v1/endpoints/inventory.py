from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_model import CharacterModel
from models.character_item_model import CharacterItemModel
from schemas.inventory_schema import InventoryEntrySchema, InventoryEquipSchema, InventoryMoveSchema, SellSchema
from core.inventory_rules import EQUIP_SLOTS, is_valid_slot, can_hold, equip_slot_for, free_bag_slot
from core.starter import can_equip
from core.quests import record_sale
from schemas.character_schema import CharacterSchemaResponse
from core.deps import get_session
from typing import List


router = APIRouter()


async def load_inventory(db: AsyncSession, character_id: int) -> list[CharacterItemModel]:
    if await db.get(CharacterModel, character_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    query = select(CharacterItemModel).where(CharacterItemModel.character_id == character_id)  # noqa
    return list((await db.execute(query)).scalars().all())


# GET Character inventory
"""Every item the character carries, bag and equipment, each with its slot"""
@router.get("/{character_id}/inventory", status_code=status.HTTP_200_OK, response_model=List[InventoryEntrySchema])
async def get_inventory(character_id: int, db: AsyncSession = Depends(get_session)):
    return await load_inventory(db, character_id)


# POST Character inventory move
"""Moves the item in from_slot to to_slot (bag <-> bag, bag <-> equipment). If to_slot holds an item, the two swap.
Equipment slots only take items of a matching equip type, in both directions of a swap"""
@router.post("/{character_id}/inventory/move", status_code=status.HTTP_200_OK, response_model=List[InventoryEntrySchema])
async def move_item(character_id: int, move: InventoryMoveSchema, db: AsyncSession = Depends(get_session)):
    entries = await load_inventory(db, character_id)
    if not (is_valid_slot(move.from_slot) and is_valid_slot(move.to_slot)):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid slot")
    by_slot = {entry.slot: entry for entry in entries}
    moving = by_slot.get(move.from_slot)
    if moving is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No item in that slot")
    if move.from_slot == move.to_slot:
        return entries
    other = by_slot.get(move.to_slot)
    if not can_hold(move.to_slot, moving.item.type) or \
            (other is not None and not can_hold(move.from_slot, other.item.type)):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Item does not fit that slot")
    job = (await db.get(CharacterModel, character_id)).job
    for entry, slot in ((moving, move.to_slot), (other, move.from_slot)):
        if entry is not None and slot in EQUIP_SLOTS and not can_equip(entry.item, job):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"Only a {entry.item.job} can equip {entry.item.name}")

    if other is None:
        moving.slot = move.to_slot
    else:   # swap through a free name: (character_id, slot) is unique
        other.slot = "_swap"
        await db.flush()
        moving.slot = move.to_slot
        await db.flush()
        other.slot = move.from_slot
    await db.commit()
    return await load_inventory(db, character_id)


# POST Character inventory equip
"""Equips the item in from_slot in the slot the rules pick for it; what was there goes back to from_slot"""
@router.post("/{character_id}/inventory/equip", status_code=status.HTTP_200_OK, response_model=List[InventoryEntrySchema])
async def equip_item(character_id: int, equip: InventoryEquipSchema, db: AsyncSession = Depends(get_session)):
    entries = await load_inventory(db, character_id)
    by_slot = {entry.slot: entry for entry in entries}
    entry = by_slot.get(equip.from_slot)
    if entry is None or equip.from_slot in EQUIP_SLOTS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No item in that bag slot")
    target = equip_slot_for(entry.item.type, set(by_slot))
    if target is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Item cannot be equipped")
    return await move_item(character_id, InventoryMoveSchema(from_slot=equip.from_slot, to_slot=target), db)


# POST Character inventory unequip
"""Takes off the item in from_slot (an equipment slot): it goes to the first free slot of its bag tab"""
@router.post("/{character_id}/inventory/unequip", status_code=status.HTTP_200_OK, response_model=List[InventoryEntrySchema])
async def unequip_item(character_id: int, unequip: InventoryEquipSchema, db: AsyncSession = Depends(get_session)):
    entries = await load_inventory(db, character_id)
    by_slot = {entry.slot: entry for entry in entries}
    entry = by_slot.get(unequip.from_slot)
    if entry is None or unequip.from_slot not in EQUIP_SLOTS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nothing equipped in that slot")
    target = free_bag_slot(set(by_slot), entry.item.type)
    if target is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The bag is full")
    return await move_item(character_id, InventoryMoveSchema(from_slot=unequip.from_slot, to_slot=target), db)


# DELETE Character inventory entry
"""Destroys an item the character carries (the whole pile, in the bag or equipped). There is no undo"""
@router.delete("/{character_id}/inventory/{entry_id}", status_code=status.HTTP_200_OK,
               response_model=List[InventoryEntrySchema])
async def destroy_item(character_id: int, entry_id: int, db: AsyncSession = Depends(get_session)):
    entries = await load_inventory(db, character_id)
    entry = next((entry for entry in entries if entry.id == entry_id), None)
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    if entry.item.permanent:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=f"{entry.item.name} cannot be destroyed")
    await db.delete(entry)
    await db.commit()
    return await load_inventory(db, character_id)


# POST Character inventory sell
"""Sells bag items to a vendor: each line is `amount` units of a bag entry. The character receives the sum of
sell_price x amount in zeny; the units leave the bag (an emptied pile disappears). Everything is checked before
anything changes, so a bad line sells nothing. Equipped items cannot be sold"""
@router.post("/{character_id}/inventory/sell", status_code=status.HTTP_200_OK)
async def sell_items(character_id: int, sale: SellSchema, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    entries = {entry.id: entry for entry in await load_inventory(db, character_id)}
    if len({line.entry_id for line in sale.items}) != len(sale.items):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="An item appears twice")
    total = 0
    for line in sale.items:
        entry = entries.get(line.entry_id)
        if entry is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
        if not entry.slot.startswith("bag_"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unequip the item first")
        if entry.item.permanent:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"{entry.item.name} cannot be sold")
        if line.amount > entry.amount:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"You only have {entry.amount} of {entry.item.name}")
        total += entry.item.sell_price * line.amount
    for line in sale.items:
        entry = entries[line.entry_id]
        if line.amount == entry.amount:
            await db.delete(entry)
        else:
            entry.amount -= line.amount
    character.zeny += total
    character.quests, completed = record_sale(character.quests, total)
    await db.commit()
    await db.refresh(character)
    return {"total": total, "completed": completed, "character": CharacterSchemaResponse.model_validate(character).model_dump(),
            "inventory": [InventoryEntrySchema.model_validate(entry).model_dump()
                          for entry in await load_inventory(db, character_id)]}
