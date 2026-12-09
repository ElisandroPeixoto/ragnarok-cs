"""Management API used by the admin panel in management/ (docs/gerenciamento.md).
Every route asks for the management password (core/deps.require_admin). Everything here edits the database directly; running
seed_data.py again puts back the seed's values for monsters, classes, items and drops."""
import base64
import binascii
import json
import re
from pathlib import Path
from fastapi import APIRouter, status, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from models.character_model import CharacterModel
from models.monsters_model import MonsterModel
from models.jobs_model import JobModel
from models.items_model import ItemModel
from models.maps_model import MapModel
from models.map_place_model import MapPlaceModel
from models.map_monster_model import MapMonsterModel
from models.monster_drop_model import MonsterDropModel
from schemas.admin_schema import (AdminCharacterUpdate, AdminMonsterUpdate, AdminJobUpdate, AdminItemUpdate,
                                  AdminMapUpdate, AdminPlaceUpdate, SpriteUpload)
from schemas.character_schema import CharacterSchemaResponse
from core.level_progression import MAX_EXP, level_for_exp, total_exp_for_level
from core.deps import get_session
from core.seed_export import build_seed


from core import sprites
from core.rest import stand_up, sit_down

router = APIRouter()

ASSETS_DIR = Path(__file__).resolve().parents[4] / "assets"
SPRITE_GROUPS = ("characters", "monsters")   # assets/sprites/<group>/<name>/

# monster combat modes: the keys of BEHAVIORS in backend/core/battle_engine.py
AI_MODES = [
    {"id": "approach_and_attack", "label": "Approach and attack",
     "description": "Walks towards the nearest enemy and attacks when it is in range."},
    {"id": "attack_every_turn", "label": "Attack only",
     "description": "Never moves; attacks the nearest enemy when it is in range."},
    {"id": "move_and_attack", "label": "Move and attack",
     "description": "Wanders around the board. Once attacked, it hits back at whoever hit it when in range."},
    {"id": "passive", "label": "Passive", "description": "Does nothing."},
]
ITEM_TYPES = ["Item", "Misc", "Card"]   # one inventory tab each (later also the equipment types: Helmet, Armor, Sword...)
ZONES = ["safe", "hostile_passive", "hostile_aggressive"]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
SHEET_NAME = re.compile(r"^[a-z0-9_]+$")


@router.get("/session", status_code=status.HTTP_204_NO_CONTENT)
async def check_session():
    """Lets the panel's login screen test a password (the router's dependency already did the checking)"""


def not_found(what: str):
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{what} not found")


def invalid(detail: str):
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def list_sheets(group: str) -> list[str]:
    """What a monster or a class can pick: monster sheet names, or body names without the gender"""
    if group == "characters":
        return sprites.list_job_sheets()
    folder = ASSETS_DIR / "sprites" / group
    if not folder.is_dir():
        return []
    return sorted(path.name for path in folder.iterdir() if (path / f"{path.name}.json").is_file())


def character_sheet_names() -> list[str]:
    """Every body and head sheet on disk"""
    bodies = [sprites.body_name(job, gender) for job in sprites.list_job_sheets() for gender in sprites.GENDERS]
    heads = [sprites.head_name(hair, gender) for gender in sprites.GENDERS for hair in sprites.list_heads(gender)]
    return [name for name in (*bodies, *heads) if sprites.find_sheet_file(name)]


def list_images(folder: str) -> list[str]:
    """Image paths (relative to assets/) directly inside assets/<folder>"""
    path = ASSETS_DIR / folder
    if not path.is_dir():
        return []
    return sorted(f"{folder}/{file.name}" for file in path.iterdir() if file.suffix.lower() in IMAGE_SUFFIXES)


def check_sheet(group: str, sheet: str) -> None:
    if sheet not in list_sheets(group):
        raise invalid(f"Sprite sheet '{sheet}' not found in assets/sprites/{group}/")


# ---------- options for the forms ----------
@router.get("/options")
async def get_options(db: AsyncSession = Depends(get_session)):
    """Lists the panel's selects need: AI modes, item types, classes, maps and the sprite sheets on disk"""
    jobs = (await db.execute(select(JobModel.name).order_by(JobModel.name))).scalars().all()
    maps = (await db.execute(select(MapModel.id, MapModel.name).order_by(MapModel.name))).all()
    return {
        "ai_modes": AI_MODES,
        "item_types": ITEM_TYPES,
        "jobs": list(jobs),
        "maps": [{"id": map_id, "name": name} for map_id, name in maps],
        "sheets": {group: list_sheets(group) for group in SPRITE_GROUPS},
        "zones": ZONES,
        "map_images": list_images("maps"),
        "background_images": list_images("maps/backgrounds"),
    }


# ---------- characters ----------
@router.get("/characters", response_model=list[CharacterSchemaResponse])
async def admin_characters(db: AsyncSession = Depends(get_session)):
    return (await db.execute(select(CharacterModel).order_by(CharacterModel.id))).scalars().all()


@router.patch("/characters/{character_id}", response_model=CharacterSchemaResponse)
async def admin_update_character(character_id: int, update: AdminCharacterUpdate,
                                 db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise not_found("Character")
    values = update.model_dump(exclude_unset=True)
    if "job" in values and await db.get(JobModel, values["job"]) is None:
        raise invalid(f"Class '{values['job']}' does not exist")
    if "current_map_id" in values:
        game_map = await db.get(MapModel, values["current_map_id"])
        if game_map is None:
            raise invalid(f"Map '{values['current_map_id']}' does not exist")
        character.current_map = game_map.name
    # the level derives from the total EXP: a new level moves the EXP to that level's start
    if "level" in values:
        values["exp"] = total_exp_for_level(values.pop("level"))
    if "exp" in values:
        values["exp"] = min(values["exp"], MAX_EXP)
        character.level = level_for_exp(values["exp"])
    # an HP edit replaces what a seated character had recovered, and they keep sitting from there
    was_sitting = character.sitting
    stand_up(character)
    for field, value in values.items():
        setattr(character, field, value)
    if character.hp > character.max_hp:
        character.hp = character.max_hp
    if was_sitting:
        sit_down(character)
    await db.commit()
    return await db.get(CharacterModel, character_id, populate_existing=True)


# ---------- monsters ----------
async def monster_response(db: AsyncSession, monster: MonsterModel) -> dict:
    drops = (await db.execute(select(MonsterDropModel.item_id, MonsterDropModel.drop_rate)
                              .where(MonsterDropModel.monster_id == monster.id)
                              .order_by(MonsterDropModel.item_id))).all()
    return {"id": monster.id, "name": monster.name, "sheet": monster.sheet, "ai": monster.ai,
            "level": monster.level, "base_exp": monster.base_exp, "max_hp": monster.max_hp,
            "max_ap": monster.max_ap,
            "drops": [{"item_id": item_id, "drop_rate": rate} for item_id, rate in drops]}


@router.get("/monsters")
async def admin_monsters(db: AsyncSession = Depends(get_session)):
    monsters = (await db.execute(select(MonsterModel).order_by(MonsterModel.name))).scalars().all()
    return [await monster_response(db, monster) for monster in monsters]


@router.patch("/monsters/{monster_id}")
async def admin_update_monster(monster_id: int, update: AdminMonsterUpdate, db: AsyncSession = Depends(get_session)):
    monster = await db.get(MonsterModel, monster_id)
    if monster is None:
        raise not_found("Monster")
    values = update.model_dump(exclude_unset=True)
    if "ai" in values and values["ai"] not in {mode["id"] for mode in AI_MODES}:
        raise invalid(f"Unknown combat mode '{values['ai']}'")
    if "sheet" in values:
        check_sheet("monsters", values["sheet"])
    drops = values.pop("drops", None)
    if drops is not None:
        known = set((await db.execute(select(ItemModel.id))).scalars().all())
        item_ids = [drop["item_id"] for drop in drops]
        unknown = sorted(set(item_ids) - known)
        if unknown:
            raise invalid(f"Unknown items: {', '.join(unknown)}")
        if len(set(item_ids)) != len(item_ids):
            raise invalid("An item can only be listed once in a monster's drops")
        await db.execute(delete(MonsterDropModel).where(MonsterDropModel.monster_id == monster.id))
        for drop in sorted(drops, key=lambda entry: entry["item_id"]):
            db.add(MonsterDropModel(monster_id=monster.id, item_id=drop["item_id"], drop_rate=drop["drop_rate"]))
    for field, value in values.items():
        setattr(monster, field, value)
    await db.commit()
    await db.refresh(monster)
    return await monster_response(db, monster)


# ---------- classes (jobs) ----------
def job_response(job: JobModel) -> dict:
    return {"name": job.name, "sheet": job.sheet, "avatar": job.avatar, "max_ap": job.max_ap}


@router.get("/jobs")
async def admin_jobs(db: AsyncSession = Depends(get_session)):
    return [job_response(job) for job in (await db.execute(select(JobModel).order_by(JobModel.name))).scalars()]


@router.patch("/jobs/{name}")
async def admin_update_job(name: str, update: AdminJobUpdate, db: AsyncSession = Depends(get_session)):
    job = await db.get(JobModel, name)
    if job is None:
        raise not_found("Class")
    values = update.model_dump(exclude_unset=True)
    if "sheet" in values:
        check_sheet("characters", values["sheet"])
    for field, value in values.items():
        setattr(job, field, value)
    await db.commit()
    await db.refresh(job)
    return job_response(job)


# ---------- items ----------
def item_response(item: ItemModel, dropped_by: list[dict]) -> dict:
    return {"id": item.id, "name": item.name, "type": item.type, "description": item.description,
            "drop_rate": item.drop_rate, "sell_price": item.sell_price, "icon": item.icon, "collection": item.collection,
            "dropped_by": dropped_by}


async def dropped_by_map(db: AsyncSession) -> dict[str, list[dict]]:
    rows = (await db.execute(select(MonsterDropModel.item_id, MonsterModel.name, MonsterDropModel.drop_rate)
                             .join(MonsterModel, MonsterModel.id == MonsterDropModel.monster_id))).all()
    result: dict[str, list[dict]] = {}
    for item_id, monster_name, rate in rows:
        result.setdefault(item_id, []).append({"monster": monster_name, "drop_rate": rate})
    return {item_id: sorted(entries, key=lambda entry: entry["monster"]) for item_id, entries in result.items()}


@router.get("/items")
async def admin_items(db: AsyncSession = Depends(get_session)):
    dropped_by = await dropped_by_map(db)
    items = (await db.execute(select(ItemModel).order_by(ItemModel.name))).scalars().all()
    return [item_response(item, dropped_by.get(item.id, [])) for item in items]


@router.patch("/items/{item_id}")
async def admin_update_item(item_id: str, update: AdminItemUpdate, db: AsyncSession = Depends(get_session)):
    item = await db.get(ItemModel, item_id)
    if item is None:
        raise not_found("Item")
    values = update.model_dump(exclude_unset=True)
    if "type" in values and values["type"] not in ITEM_TYPES:
        raise invalid(f"Unknown item type '{values['type']}'")
    for field, value in values.items():
        setattr(item, field, value)
    await db.commit()
    await db.refresh(item)
    return item_response(item, (await dropped_by_map(db)).get(item.id, []))


# ---------- sprite sheets ----------
@router.get("/sprites")
async def admin_sprites():
    """Every sheet on disk with its JSON (frame size, anchor, clips), for the previews"""
    sheets = []
    for group in SPRITE_GROUPS:
        for name in (character_sheet_names() if group == "characters" else list_sheets(group)):
            sheets.append({"group": group, "name": name, "json": sprites.get_sheet(name)})
    return sheets


@router.post("/sprites/{group}/{name}", status_code=status.HTTP_201_CREATED)
async def admin_upload_sprite(group: str, name: str, upload: SpriteUpload):
    """Saves (or replaces) assets/sprites/<group>/<name>/<name>_sheet.png and <name>.json"""
    if group not in SPRITE_GROUPS:
        raise invalid(f"Group must be one of: {', '.join(SPRITE_GROUPS)}")
    if not SHEET_NAME.match(name):
        raise invalid("The sheet name may only have lowercase letters, digits and _")
    try:
        png = base64.b64decode(upload.sheet_png_base64, validate=True)
    except (binascii.Error, ValueError):
        raise invalid("The PNG is not valid base64")
    if not png.startswith(b"\x89PNG"):
        raise invalid("The sheet must be a PNG file")
    data = dict(upload.sheet_json)
    missing = [key for key in ("frame_w", "frame_h", "anchor_x", "anchor_y", "clips") if key not in data]
    if missing:
        raise invalid(f"The JSON is missing: {', '.join(missing)}")
    folder = ASSETS_DIR / "sprites" / group / name
    if group == "characters":
        # <hair number>_<gender> is a head, anything else a body; an existing sheet is replaced where it is
        gender = name.rsplit("_", 1)[-1]
        if gender not in sprites.GENDERS:
            raise invalid("A character sheet name ends with _male or _female (e.g. novice_male, 5_female)")
        existing = sprites.find_sheet_file(name)
        kind = "heads" if re.fullmatch(rf"\d+_{gender}", name) else "jobs"
        folder = existing.parent if existing else sprites.character_dir(gender, kind) / name
    data["src"] = (folder / f"{name}_sheet.png").relative_to(ASSETS_DIR).as_posix()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}_sheet.png").write_bytes(png)
    (folder / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    sprites.clear_cache()   # the game reads sheets through core/sprites.py
    return {"group": group, "name": name, "json": data}


# ---------- maps ----------
def place_response(place: MapPlaceModel) -> dict:
    return {"id": place.id, "name": place.name, "kind": place.kind, "x": place.x, "y": place.y,
            "direction": place.direction, "travel_seconds": place.travel_seconds,
            "target_map_id": place.target_map_id,
            "target_name": place.target_map.name if place.target_map else None}


def map_response(game_map: MapModel) -> dict:
    return {"id": game_map.id, "name": game_map.name, "level_range": game_map.level_range, "zone": game_map.zone,
            "about": game_map.about, "town_image": game_map.town_image, "background_image": game_map.background_image,
            "parent_map_id": game_map.parent_map_id,
            "monsters": [{"name": spawn.monster.name, "spawn_rate": spawn.spawn_rate}
                         for spawn in game_map.monster_spawns],
            # routes: the exits drawn on the town map (the travel time is set on each one)
            "routes": [place_response(place) for place in game_map.places if place.kind == "exit"]}


def map_query():
    return select(MapModel).options(
        selectinload(MapModel.places).selectinload(MapPlaceModel.target_map),
        selectinload(MapModel.monster_spawns).selectinload(MapMonsterModel.monster))


@router.get("/maps")
async def admin_maps(db: AsyncSession = Depends(get_session)):
    maps = (await db.execute(map_query().order_by(MapModel.name))).scalars().all()
    return [map_response(game_map) for game_map in maps]


@router.patch("/maps/{map_id}")
async def admin_update_map(map_id: str, update: AdminMapUpdate, db: AsyncSession = Depends(get_session)):
    game_map = (await db.execute(map_query().where(MapModel.id == map_id))).scalar_one_or_none()
    if game_map is None:
        raise not_found("Map")
    values = update.model_dump(exclude_unset=True)
    if "zone" in values and values["zone"] not in ZONES:
        raise invalid(f"Unknown zone '{values['zone']}'")
    for field, folder in (("town_image", "maps"), ("background_image", "maps/backgrounds")):
        if field in values:
            if not values[field]:
                values[field] = None
            elif values[field] not in list_images(folder):
                raise invalid(f"Image '{values[field]}' not found in assets/{folder}/")
    for field, value in values.items():
        setattr(game_map, field, value)
    if "name" in values:   # characters carry the name of the map they are in
        for character in (await db.execute(select(CharacterModel)
                                           .where(CharacterModel.current_map_id == map_id))).scalars():
            character.current_map = game_map.name
    await db.commit()
    game_map = (await db.execute(map_query().where(MapModel.id == map_id)
                                 .execution_options(populate_existing=True))).scalar_one()
    return map_response(game_map)


@router.patch("/maps/{map_id}/routes/{place_id}")
async def admin_update_route(map_id: str, place_id: int, update: AdminPlaceUpdate,
                             db: AsyncSession = Depends(get_session)):
    place = await db.get(MapPlaceModel, place_id)
    if place is None or place.map_id != map_id or place.kind != "exit":
        raise not_found("Route")
    for field, value in update.model_dump(exclude_unset=True).items():
        setattr(place, field, value)
    await db.commit()
    await db.refresh(place)
    return place_response(place)


# ---------- seed export ----------
SEED_FILE = Path(__file__).resolve().parents[3] / "seed_data.py"


@router.get("/export/seed", response_class=PlainTextResponse)
async def admin_export_seed(db: AsyncSession = Depends(get_session)):
    """A new seed_data.py with the current data of the database (skills, classes, items, monsters, maps). Nothing is
    written to disk: the panel offers it as a download, to replace backend/seed_data.py by hand"""
    try:
        return await build_seed(db, SEED_FILE.read_text(encoding="utf-8"))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error))
