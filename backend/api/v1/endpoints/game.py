"""Settings the client needs to lay the game out (it owns no rules: the numbers come from here)"""
from fastapi import APIRouter
from core.inventory_rules import BAG_ROWS, BAG_COLUMNS, TAB_SIZE, TABS, EQUIP_SLOTS

router = APIRouter()

TAB_LABELS = {"Card": "Cards"}


"""The bag's size and tabs (docs/inventario.md) and the equipment slots"""
@router.get("/config")
async def get_config():
    return {"inventory": {"rows": BAG_ROWS, "columns": BAG_COLUMNS, "tab_size": TAB_SIZE,
                          "tabs": [TAB_LABELS.get(tab, tab) for tab in TABS],
                          "equipment_slots": list(EQUIP_SLOTS)}}
