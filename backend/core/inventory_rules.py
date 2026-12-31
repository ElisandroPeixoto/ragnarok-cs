"""Inventory rules (docs/inventario.md): the bag's size, the equipment slots and which item types each slot takes"""

BAG_ROWS = 8
BAG_COLUMNS = 5
TAB_SIZE = BAG_ROWS * BAG_COLUMNS   # slots of each inventory tab

# item types (ItemModel.type). Misc, Item and Card have their own tab; every other type (weapons, armor...) is
# equipment and goes in the Equips tab
MISC = "Misc"
ITEM = "Item"
CARD = "Card"
WEAPON_TYPES = {"Sword", "Rod", "Axe", "Dagger", "Mace", "Spear", "Bow", "Two-Handed Sword"}

# the inventory tabs, in display order; the bag slots are numbered through all of them: tab 0 has bag_0..bag_39,
# tab 1 bag_40..bag_79 and so on
TABS = ["Equips", "Item", "Misc", "Card"]
BAG_SIZE = TAB_SIZE * len(TABS)


def tab_of(item_type: str) -> int:
    """Index of the tab an item of this type lives in"""
    return {ITEM: 1, MISC: 2, CARD: 3}.get(item_type, 0)


# equipment slot of the character -> item types it accepts
EQUIP_SLOTS = {
    "head": {"Helmet"},
    "armor": {"Armor"},
    "right_hand": WEAPON_TYPES,
    "left_hand": WEAPON_TYPES | {"Shield"},
    "face": {"Face"},   # no face items yet
    "garment": {"Cape"},   # shown as Robe
    "shoes": {"Boots"},
    "accessory_1": {"Accessory"},
    "accessory_2": {"Accessory"},
}

# types whose units pile up in a single slot (equipment takes one slot per piece)
STACKABLE_TYPES = {MISC, ITEM, CARD}


def is_usable_weapon(slot: str, item_type: str, item_job: str | None, job: str) -> bool:
    """A weapon in one of the hands that a character of this class may use (what a hunt asks for)"""
    return slot in ("right_hand", "left_hand") and item_type in WEAPON_TYPES and item_job in (None, job)


def bag_slot(index: int) -> str:
    return f"bag_{index}"


def is_valid_slot(slot: str) -> bool:
    if slot in EQUIP_SLOTS:
        return True
    if slot.startswith("bag_") and slot[4:].isdigit():
        return 0 <= int(slot[4:]) < BAG_SIZE
    return False


def can_hold(slot: str, item_type: str) -> bool:
    """Whether an item of this type may sit in the slot; a bag slot takes the items of its own tab"""
    if slot in EQUIP_SLOTS:
        return item_type in EQUIP_SLOTS[slot]
    return is_valid_slot(slot) and int(slot[4:]) // TAB_SIZE == tab_of(item_type)


def equip_slot_for(item_type: str, occupied: set[str]) -> str | None:
    """Where an item goes when the player just asks to equip it (double click): a weapon always to the right hand,
    anything else to the first empty slot that takes it, or in place of the first one. None = not equipment"""
    slots = [slot for slot, types in EQUIP_SLOTS.items() if item_type in types]
    if not slots:
        return None
    if item_type in WEAPON_TYPES:
        return slots[0]
    return next((slot for slot in slots if slot not in occupied), slots[0])


def free_bag_slot(occupied: set[str], item_type: str) -> str | None:
    """First empty slot of the item's tab, left to right and top to bottom; None when the tab is full"""
    first = tab_of(item_type) * TAB_SIZE
    for index in range(first, first + TAB_SIZE):
        if bag_slot(index) not in occupied:
            return bag_slot(index)
    return None
