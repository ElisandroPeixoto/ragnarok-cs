"""Settings the client needs to lay the game out (it owns no rules: the numbers come from here)"""
from fastapi import APIRouter
from core.inventory_rules import BAG_ROWS, BAG_COLUMNS, TAB_SIZE, TABS, EQUIP_SLOTS
from core.sprites import GENDERS, character_sheet, head_name, list_heads
from core import wiki

router = APIRouter()

TAB_LABELS = {"Card": "Cards"}
STARTING_SHEET = "novice"   # the body every new character has


"""What a new character can look like: for each gender, the hairs with their head sheet and the whole sprite"""
@router.get("/appearance")
async def get_appearance():
    return {"genders": [{"id": gender, "hairs": [
        {"hair": hair, "head": head_name(hair, gender), "sheet": character_sheet(STARTING_SHEET, gender, hair)}
        for hair in list_heads(gender)]} for gender in GENDERS]}


"""The Wiki's classes and quests (core/wiki.py)"""
@router.get("/wiki")
async def get_wiki():
    return {"classes": wiki.classes(), "quests": wiki.quests()}


"""The bag's size and tabs (docs/inventario.md) and the equipment slots"""
@router.get("/config")
async def get_config():
    return {"inventory": {"rows": BAG_ROWS, "columns": BAG_COLUMNS, "tab_size": TAB_SIZE,
                          "tabs": [TAB_LABELS.get(tab, tab) for tab in TABS],
                          "equipment_slots": list(EQUIP_SLOTS)}}
