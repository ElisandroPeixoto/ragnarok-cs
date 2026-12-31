from typing import Optional
from pydantic import BaseModel, Field


class ItemSchema(BaseModel):
    id: str
    name: str
    type: str
    description: str = ""
    drop_rate: float = 0.0
    sell_price: int = 0
    job: Optional[str] = None       # only this class may equip it
    permanent: bool = False         # cannot be sold or destroyed (the starting weapon)
    icon: Optional[str] = None
    collection: Optional[str] = None
    bonus: list[str] = []           # what it adds when equipped (core/equipment.py)

    class Config:
        from_attributes = True


class InventoryEntrySchema(BaseModel):
    id: int
    slot: str
    amount: int
    item: ItemSchema

    class Config:
        from_attributes = True


class SellLineSchema(BaseModel):
    """`amount` units of the bag entry `entry_id`"""
    entry_id: int
    amount: int = Field(ge=1)


class SellSchema(BaseModel):
    items: list[SellLineSchema] = Field(min_length=1)


class InventoryEquipSchema(BaseModel):
    """Double click on the item in `from_slot` (equip or unequip): the backend picks where it goes"""
    from_slot: str


class InventoryMoveSchema(BaseModel):
    """Drag of the item in `from_slot` onto `to_slot`; an item already there swaps places with it"""
    from_slot: str
    to_slot: str
