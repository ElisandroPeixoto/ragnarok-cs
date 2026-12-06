from services.api_client import api


API_PREFIX = "/api/v1/characters"

BAG_ROWS = 8
BAG_COLUMNS = 5
TAB_SIZE = BAG_ROWS * BAG_COLUMNS   # slots of each tab; the bag slots are numbered through all the tabs

# the inventory tabs: (label, the item type that lives in it; None = every equipment type). Mirror of
# backend/core/inventory_rules.py TABS / tab_of
TABS = [("Equips", None), ("Item", "Item"), ("Misc", "Misc"), ("Cards", "Card")]
TAB_OF_TYPE = {"Item": 1, "Misc": 2, "Card": 3}


def tab_of(item_type: str) -> int:
    return TAB_OF_TYPE.get(item_type, 0)


# equipment slot -> item types it accepts (mirror of backend/core/inventory_rules.py EQUIP_SLOTS)
WEAPON_TYPES = {"Sword", "Rod", "Axe", "Dagger", "Mace", "Spear", "Bow"}
EQUIP_SLOTS = {
    "head": {"Helmet"},
    "armor": {"Armor"},
    "right_hand": WEAPON_TYPES,
    "left_hand": WEAPON_TYPES | {"Shield"},
    "garment": {"Cape"},
    "shoes": {"Boots"},
    "accessory_1": {"Accessory"},
    "accessory_2": {"Accessory"},
}


def bag_slot(index: int) -> str:
    return f"bag_{index}"


def can_hold(slot: str, item: dict | None) -> bool:
    """Whether the item may sit in the slot (None = nothing, always fine); a bag slot takes the items of its own tab"""
    if item is None:
        return True
    if slot not in EQUIP_SLOTS:
        return int(slot[4:]) // TAB_SIZE == tab_of(item.get("type"))
    return item.get("type") in EQUIP_SLOTS[slot]


def move_entries(entries: list[dict], from_slot: str, to_slot: str) -> list[dict] | None:
    """Local copy of the move the backend makes: the item in from_slot goes to to_slot and an item already there
    swaps places with it. Returns the new list, or None when the move is not allowed"""
    by_slot = {entry["slot"]: entry for entry in entries}
    moving, other = by_slot.get(from_slot), by_slot.get(to_slot)
    if moving is None or from_slot == to_slot:
        return None
    if not can_hold(to_slot, moving["item"]) or not can_hold(from_slot, other["item"] if other else None):
        return None
    result = []
    for entry in entries:
        if entry is moving:
            entry = {**entry, "slot": to_slot}
        elif entry is other:
            entry = {**entry, "slot": from_slot}
        result.append(entry)
    return result


class InventoryService:
    """Handles inventory-related API calls"""

    @staticmethod
    async def get_inventory(character_id: int) -> list[dict]:
        """Every item the character carries: [{"id", "slot", "amount", "item": {...}}]"""
        return await api.get(f"{API_PREFIX}/{character_id}/inventory")

    @staticmethod
    async def move_item(character_id: int, from_slot: str, to_slot: str) -> list[dict]:
        """Moves (or swaps) an item between slots; returns the whole inventory as saved"""
        return await api.post(f"{API_PREFIX}/{character_id}/inventory/move",
                              json={"from_slot": from_slot, "to_slot": to_slot})

    @staticmethod
    async def destroy_item(character_id: int, entry_id: int) -> list[dict]:
        """Destroys an inventory entry (the whole pile); returns the whole inventory as saved"""
        return await api.delete_json(f"{API_PREFIX}/{character_id}/inventory/{entry_id}")

    @staticmethod
    async def sell_items(character_id: int, lines: list[dict]) -> dict:
        """Sells bag items to a vendor: lines = [{"entry_id", "amount"}]. Returns {"total", "character", "inventory"}"""
        return await api.post(f"{API_PREFIX}/{character_id}/inventory/sell", json={"items": lines})
