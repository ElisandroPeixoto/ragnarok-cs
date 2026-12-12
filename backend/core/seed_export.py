"""Builds a new seed_data.py from the data in the database (management panel: Export page).

Only the data tables of the seed (SKILLS, JOBS, ITEMS, MONSTERS and MAPS) are rewritten from the database; everything
else in the current seed_data.py (the code that fills the database, the helper loops, the comments above each table)
is kept as it is. Comments written *inside* those five tables are not kept."""
import ast
import json
from sqlalchemy import literal_column
from core.database import engine
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from core.attributes import MONSTER_STATS
from core.drop_rules import CARD_DROP_RATE, CARD_SELL_PRICE
from models.items_model import ItemModel
from models.job_skill_model import JobSkillModel
from models.jobs_model import JobModel
from models.map_connection_model import MapConnectionModel
from models.map_monster_model import MapMonsterModel
from models.map_place_model import MapPlaceModel
from models.maps_model import MapModel
from models.monster_drop_model import MonsterDropModel
from models.monster_skill_model import MonsterSkillModel
from models.monsters_model import MonsterModel
from models.npcs_model import NpcModel
from models.skills_model import SkillModel

TABLES = ("SKILLS", "JOBS", "ITEMS", "MONSTERS", "MAPS")   # the assignments of seed_data.py that are rewritten
DEFAULT_TRAVEL_SECONDS = 5   # the seed's default for exits (seed_data.DEFAULT_TRAVEL_SECONDS); other places use 0


# ---------- literals ----------
def text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def number(value) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return repr(value)


def inserted(model):
    """Rows in the order they were inserted, which is the order the seed lists them in"""
    # SQLite keeps insertion order in rowid; Postgres in the physical position ctid
    order = "rowid" if engine.dialect.name == "sqlite" else "ctid"
    return select(model).order_by(literal_column(f"{model.__tablename__}.{order}"))


# ---------- tables ----------
async def skills_table(db: AsyncSession) -> str:
    lines = ["SKILLS = {"]
    for skill in (await db.execute(inserted(SkillModel))).scalars():
        lines.append(f'    {text(skill.name)}: {{"ap_cost": {number(skill.ap_cost)}, "damage": {number(skill.damage)}, '
                     f'"range": {number(skill.range)}, "icon": {text(skill.icon)},\n'
                     f'        "description": {text(skill.description)}}},')
    return "\n".join(lines + ["}"])


async def jobs_table(db: AsyncSession) -> str:
    skill_names = {skill.id: skill.name for skill in (await db.execute(select(SkillModel))).scalars()}
    links = (await db.execute(select(JobSkillModel).order_by(JobSkillModel.slot))).scalars().all()
    lines = ["JOBS = {"]
    for job in (await db.execute(inserted(JobModel))).scalars():
        skills = [skill_names[link.skill_id] for link in links if link.job_name == job.name]
        lines += [f"    {text(job.name)}: {{",
                  f'        "sheet": {text(job.sheet)}, "avatar": {text(job.avatar)},',
                  f'        "max_ap": {number(job.max_ap)}, "offset_x": {number(job.offset_x)}, "offset_y": {number(job.offset_y)},',
                  f'        "skills": [{", ".join(text(name) for name in skills)}],',
                  "    },"]
    return "\n".join(lines + ["}"])


async def items_table(db: AsyncSession) -> str:
    # "icon" and "collection" are not written: the seed builds them from the id (and checks the files exist)
    lines = ["ITEMS = {"]
    for item in (await db.execute(inserted(ItemModel))).scalars():
        rate = "CARD_DROP_RATE" if item.id.endswith("_card") and item.drop_rate == CARD_DROP_RATE \
            else number(item.drop_rate)
        default_price = CARD_SELL_PRICE if item.id.endswith("_card") else 0   # the default is left out
        price = f', "sell_price": {item.sell_price}' if item.sell_price != default_price else ""
        job = f', "job": {text(item.job)}' if item.job else ""
        lines += [f'    {text(item.id)}: {{"name": {text(item.name)}, "type": {text(item.type)}, "drop_rate": {rate}{price}{job},',
                  f'        "description": {text(item.description)}}},']
    return "\n".join(lines + ["}"])


async def monsters_table(db: AsyncSession) -> str:
    skill_names = {skill.id: skill.name for skill in (await db.execute(select(SkillModel))).scalars()}
    item_rates = {item.id: item.drop_rate for item in (await db.execute(select(ItemModel))).scalars()}
    skill_links = (await db.execute(select(MonsterSkillModel).order_by(MonsterSkillModel.slot))).scalars().all()
    drops = (await db.execute(select(MonsterDropModel)
                              .order_by(literal_column("monster_drops.rowid")))).scalars().all()
    lines = ["MONSTERS = {"]
    for monster in (await db.execute(inserted(MonsterModel))).scalars():
        skills = [skill_names[link.skill_id] for link in skill_links if link.monster_id == monster.id]
        lines += [f"    {text(monster.name)}: {{",
                  f'        "sheet": {text(monster.sheet)}, "level": {number(monster.level)}, '
                  f'"base_exp": {number(monster.base_exp)}, "max_hp": {number(monster.max_hp)}, '
                  f'"max_ap": {number(monster.max_ap)}, "ai": {text(monster.ai)},',
                  "        " + " ".join(f'"{stat}": {number(getattr(monster, stat))},' for stat in MONSTER_STATS),
                  f'        "offset_x": {number(monster.offset_x)}, "offset_y": {number(monster.offset_y)},',
                  f'        "skills": [{", ".join(text(name) for name in skills)}],']
        entries = []
        for drop in (d for d in drops if d.monster_id == monster.id):
            # the item's id alone means "its default rate"; otherwise (item id, this monster's rate in percent)
            same = item_rates.get(drop.item_id) == drop.drop_rate
            entries.append(text(drop.item_id) if same else f"({text(drop.item_id)}, {number(drop.drop_rate)})")
        if entries:
            lines.append(f'        "drops": [{", ".join(entries)}],')
        lines.append("    },")
    return "\n".join(lines + ["}"])


def place_line(place: MapPlaceModel) -> str:
    start = (f'{{"name": {text(place.name)}, "kind": {text(place.kind)}, "icon": {text(place.icon)}, '
             f'"x": {number(place.x)}, "y": {number(place.y)}')
    extra = []
    if place.target_map_id:
        extra.append(f'"target": {text(place.target_map_id)}')
    if place.direction:
        extra.append(f'"direction": {text(place.direction)}')
    if place.travel_seconds != (DEFAULT_TRAVEL_SECONDS if place.kind == "exit" else 0):
        extra.append(f'"travel_seconds": {number(place.travel_seconds)}')
    if not extra:
        return f"            {start}}},"
    return f"            {start},\n             {', '.join(extra)}}},"


async def maps_table(db: AsyncSession) -> str:
    places = (await db.execute(select(MapPlaceModel).order_by(MapPlaceModel.map_id, MapPlaceModel.slot))).scalars().all()
    place_names = {place.id: place.name for place in places}
    npcs = (await db.execute(inserted(NpcModel))).scalars().all()
    monster_names = {m.id: m.name for m in (await db.execute(select(MonsterModel))).scalars()}
    spawns = (await db.execute(inserted(MapMonsterModel))).scalars().all()
    connections = (await db.execute(inserted(MapConnectionModel))).scalars().all()
    lines = ["MAPS = {"]
    for game_map in (await db.execute(inserted(MapModel))).scalars():
        lines += [f"    {text(game_map.id)}: {{",
                  f'        "name": {text(game_map.name)}, "level_range": {text(game_map.level_range)}, '
                  f'"zone": {text(game_map.zone)},',
                  f'        "about": {text(game_map.about)},']
        if game_map.parent_map_id:
            lines.append(f'        "parent": {text(game_map.parent_map_id)},')
        if game_map.town_image:
            lines.append(f'        "town_image": {text(game_map.town_image)},')
        if game_map.background_image:
            lines.append(f'        "background_image": {text(game_map.background_image)},')
        lines.append('        "places": [')
        lines += [place_line(place) for place in places if place.map_id == game_map.id]
        lines.append("        ],")
        lines.append('        "npcs": [')
        for npc in (n for n in npcs if n.map_id == game_map.id):
            lines.append(f'            ({text(npc.name)}, {text(npc.image)}, {text(place_names.get(npc.place_id, ""))}, '
                         f'{text(npc.greeting)}' + (f', {text(npc.role)}' if npc.role else '') + '),')
        lines.append("        ],")
        monsters = ", ".join(f"({text(monster_names[s.monster_id])}, {number(s.spawn_rate)})"
                             for s in spawns if s.map_id == game_map.id)
        lines.append(f'        "monsters": [{monsters}],   # spawn chances, in percent')
        navigation = ", ".join(text(c.to_map_id) for c in connections if c.from_map_id == game_map.id)
        lines += [f'        "navigation": [{navigation}],', "    },"]
    return "\n".join(lines + ["}"])


BUILDERS = {"SKILLS": skills_table, "JOBS": jobs_table, "ITEMS": items_table, "MONSTERS": monsters_table,
            "MAPS": maps_table}


async def build_seed(db: AsyncSession, current_source: str) -> str:
    """current_source = the present seed_data.py; returns it with the five data tables rewritten from the database"""
    lines = current_source.splitlines()
    spans = {}
    for node in ast.parse(current_source).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in TABLES:
            spans[node.targets[0].id] = (node.lineno - 1, node.end_lineno)
    missing = [name for name in TABLES if name not in spans]
    if missing:
        raise ValueError(f"seed_data.py has no {', '.join(missing)} table to replace")
    for name, (start, end) in sorted(spans.items(), key=lambda entry: entry[1][0], reverse=True):
        lines[start:end] = (await BUILDERS[name](db)).splitlines()
    return "\n".join(lines) + "\n"
