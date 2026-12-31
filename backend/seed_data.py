from pathlib import Path
import asyncio
from sqlalchemy import delete, update
from sqlalchemy.future import select
from core.config import DBBaseModel
from core.database import engine, Session
from models.maps_model import MapModel
from models.npcs_model import NpcModel
from models.monsters_model import MonsterModel
from models.map_monster_model import MapMonsterModel
from models.map_connection_model import MapConnectionModel
from models.map_place_model import MapPlaceModel
from models.skills_model import SkillModel
from models.jobs_model import JobModel
from models.job_skill_model import JobSkillModel
from models.monster_skill_model import MonsterSkillModel
from models.character_model import CharacterModel
from models.items_model import ItemModel
from models.character_item_model import CharacterItemModel
from models.monster_drop_model import MonsterDropModel
from core.drop_rules import CARD_DROP_RATE, CARD_SELL_PRICE
from core.starter import STARTERS
from core.equipment import NOVICE_GEAR
from core.classes import FIRST_CLASSES
from core.skills import ALL_SKILLS, BASIC_ATTACK
from core.inventory_rules import can_hold, free_bag_slot
from core.level_progression import MAX_EXP, level_for_exp
from core.migrations import add_missing_columns


"""
THIS FILE IS ONLY TO INSERT NEW DATA ON THE DATABASE, STILL THERE IS NO ADMIN INTERFACE
"""


SKILLS = {
    # "damage" is a percent of the attacker's attack (docs/atributos.md)
    "Basic Attack": BASIC_ATTACK,
    **ALL_SKILLS,
}

JOBS = {
    "Novice": {
        "sheet": "novice", "avatar": "characters_badges/0_novice_badge.png",
        "max_ap": 4, "max_mp": 3, "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
    },
    **FIRST_CLASSES,   # core/classes.py
}

# item catalogue. "type" is Item (usable), Misc (materials) or Card, one inventory tab each (later also Helmet, Armor, Sword...); "drop_rate" is the
# chance in percent that a monster which drops the item (MONSTERS[...]["drops"]) leaves it when killed; every card
# uses CARD_DROP_RATE; "sell_price" (optional, zeny) is what a merchant pays for one: new items start at 0 (cards at CARD_SELL_PRICE, 1) and a re-seed keeps the prices set in the management panel. Images live in assets/items/<id>/: icon.png (inventory) and collection.png (details pop up);
# every card (id ending in "_card") shares the same two images, in assets/items/cards/
ITEMS = {
    **{item_id: dict(data) for item_id, data in STARTERS.values()},   # the starting weapons (core/starter.py)
    **{item_id: dict(data) for item_id, data in NOVICE_GEAR.items()},   # the Novice's first set (core/equipment.py)
    "jellopy": {"name": "Jellopy", "type": "Misc", "drop_rate": 70, "sell_price": 6,
        "description": "A small, glossy crystal formed inside the bodies of soft monsters. Merchants buy it in bulk."},
    "empty_bottle": {"name": "Empty Bottle", "type": "Misc", "drop_rate": 15, "sell_price": 100,
        "description": "A clean glass bottle. Alchemists fill it with potions."},
    "apple": {"name": "Apple", "type": "Item", "drop_rate": 2, "sell_price": 10,
        "description": "A crisp, juicy red apple, sweet enough to tempt any Poring."},
    "poring_card": {"name": "Poring Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Poring. Very few adventurers ever find one."},
    "clover": {"name": "Clover", "type": "Misc", "drop_rate": 20, "sell_price": 6,
        "description": "A small green clover. Some say it brings a little luck to whoever carries it."},
    "feather": {"name": "Feather", "type": "Misc", "drop_rate": 50, "sell_price": 13,
        "description": "A soft, light feather, good for stuffing pillows and crafting arrows."},
    "fly_wing": {"name": "Fly Wing", "type": "Item", "drop_rate": 2, "sell_price": 50,
        "description": "A thin, shimmering wing. Said to carry its owner to a random spot nearby."},
    "lunatic_card": {"name": "Lunatic Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Lunatic. Very few adventurers ever find one."},
    "trunk": {"name": "Trunk", "type": "Misc", "drop_rate": 45, "sell_price": 34,
        "description": "A sturdy piece of tree trunk. Carpenters always need more."},
    "tree_root": {"name": "Tree Root", "type": "Misc", "drop_rate": 10, "sell_price": 250,
        "description": "A twisted root pulled from an old tree, full of the forest's vigor."},
    "resin": {"name": "Resin", "type": "Misc", "drop_rate": 15, "sell_price": 47,
        "description": "Sticky sap that hardens into amber. Used as glue and for varnish."},
    "potato": {"name": "Potato", "type": "Item", "drop_rate": 7, "sell_price": 20,
        "description": "A plain, earthy potato. Filling, if not very exciting."},
    "wilow_card": {"name": "Wilow Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Wilow. Very few adventurers ever find one."},
    "chrysalis": {"name": "Chrysalis", "type": "Misc", "drop_rate": 55, "sell_price": 8,
        "description": "The hard shell a Pupa grows around itself while it waits to become something else."},
    "feather_of_birds": {"name": "Feather of Birds", "type": "Misc", "drop_rate": 50, "sell_price": 15,
        "description": "A strong feather from a bird of the forest. Light, and good for flying arrows."},
    "fluff": {"name": "Fluff", "type": "Misc", "drop_rate": 60, "sell_price": 23,
        "description": "A tuft of soft fluff, warm to the touch."},
    "iron_ore": {"name": "Iron Ore", "type": "Misc", "drop_rate": 2, "sell_price": 400,
        "description": "A rough lump of iron ore. A blacksmith can make something of it."},
    "red_herb": {"name": "Red Herb", "type": "Item", "drop_rate": 5, "sell_price": 4,
        "description": "A medicinal herb with red leaves, used to mend small wounds."},
    "shell": {"name": "Shell", "type": "Misc", "drop_rate": 20, "sell_price": 22,
        "description": "A hard, empty shell. It is lighter than it looks."},
    "sticky_mucus": {"name": "Sticky Mucus", "type": "Misc", "drop_rate": 25,
        "description": "A clump of gooey mucus that clings to everything."},
    "fabre_card": {"name": "Fabre Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Fabre. Very few adventurers ever find one."},
    "pupa_card": {"name": "Pupa Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Pupa. Very few adventurers ever find one."},
    "picky_card": {"name": "Picky Card", "type": "Card", "drop_rate": CARD_DROP_RATE,
        "description": "A card holding the essence of a Picky. Very few adventurers ever find one."},
}
for _item_id, _item in ITEMS.items():
    _folder = "cards" if _item_id.endswith("_card") else _item_id
    # an image that is not in assets/items yet is left empty (the panel and the bag show a "?")
    for _field, _file in (("icon", "icon.png"), ("collection", "collection.png")):
        _path = f"items/{_folder}/{_file}"
        _item[_field] = _path if (Path(__file__).resolve().parent.parent / "assets" / _path).is_file() else None

# "sheet" is the folder in assets/sprites/monsters: used in battle and as the monster's picture on maps
MONSTERS = {
    "Poring": {
        "sheet": "poring", "level": 1, "base_exp": 6, "max_hp": 50, "max_ap": 3, "max_mp": 2, "ai": "move_and_attack",
        "attack": 4, "magic_attack": 2, "long_range_attack": 2, "defense": 1, "magic_defense": 2,
        "hit": 2, "flee": 2, "critical": 1.3, "aspd": 1, "cast_reduction": 0, "hp_regen": 2,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": ["jellopy", "empty_bottle", ("apple", 10), "poring_card"],
    },
    "Lunatic": {
        "sheet": "lunatic", "level": 1, "base_exp": 8, "max_hp": 45, "max_ap": 3, "max_mp": 3, "ai": "move_and_attack",
        "attack": 4, "magic_attack": 2, "long_range_attack": 2, "defense": 1, "magic_defense": 1,
        "hit": 3, "flee": 6, "critical": 2, "aspd": 6, "cast_reduction": 0, "hp_regen": 2,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": [("apple", 20), "clover", "feather", "fly_wing", "lunatic_card"],
    },
    "Wilow": {
        "sheet": "wilow", "level": 1, "base_exp": 10, "max_hp": 55, "max_ap": 3, "max_mp": 2, "ai": "move_and_attack",
        "attack": 5, "magic_attack": 6, "long_range_attack": 4, "defense": 5, "magic_defense": 4,
        "hit": 3, "flee": 1, "critical": 1, "aspd": 0, "cast_reduction": 0, "hp_regen": 2,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": [("trunk", 35), "tree_root", "resin", "potato", "wilow_card"],
    },
    "Fabre": {
        "sheet": "fabre", "level": 2, "base_exp": 12, "max_hp": 65, "max_ap": 3, "max_mp": 2, "ai": "move_and_attack",
        "attack": 6, "magic_attack": 3, "long_range_attack": 4, "defense": 3, "magic_defense": 2,
        "hit": 4, "flee": 3, "critical": 1.3, "aspd": 2, "cast_reduction": 0, "hp_regen": 3,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": ["fluff", ("feather", 20), ("clover", 10), "fabre_card"],
    },
    "Pupa": {
        "sheet": "pupa", "level": 2, "base_exp": 11, "max_hp": 80, "max_ap": 3, "max_mp": 0, "ai": "passive",
        "attack": 1, "magic_attack": 1, "long_range_attack": 1, "defense": 10, "magic_defense": 6,
        "hit": 2, "flee": 0, "critical": 0, "aspd": 0, "cast_reduction": 0, "hp_regen": 4,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": [("sticky_mucus", 6), "shell", "iron_ore", "chrysalis", "pupa_card"],
    },
    "Picky": {
        "sheet": "picky", "level": 2, "base_exp": 13, "max_hp": 60, "max_ap": 3, "max_mp": 3, "ai": "move_and_attack",
        "attack": 6, "magic_attack": 2, "long_range_attack": 4, "defense": 2, "magic_defense": 2,
        "hit": 4, "flee": 6, "critical": 2, "aspd": 5, "cast_reduction": 0, "hp_regen": 3,
        "offset_x": 0, "offset_y": 0,
        "skills": ["Basic Attack"],
        "drops": ["feather_of_birds", ("feather", 20), "red_herb", "picky_card"],
    },
}

# zone: "safe", "hostile_passive" or "hostile_aggressive" (only "safe" shows a label, "Safe Zone", on the map header and on routes to the map)
# town_image: the town map the markers are drawn over (assets/maps; None = an empty square)
# parent: set only for buildings (indoor maps: the screen shows the town_image as the place's icon, with the NPCs
#   as the main content), the map they stand in. A map with no areas lists all its NPCs (area None)
# background_image: the faded picture behind the map screen (assets/maps/backgrounds)
# places: markers over the town map, in display order. x/y = marker center as a fraction of the town image size.
#   kind "area" holds NPCs, "building" is a place to enter (link comes later), "exit" leads to the "target"
#   map in "direction" (keep that map in "navigation" too). "icon" is a key the frontend turns into an icon
# npcs: (name, image, area name, greeting[, role]); "role" "vendor" gives the NPC Buy / Sell buttons and "sailor" makes Talk open the port's destinations; the area must be a place of kind "area" with a unique name (None in indoor maps)
FIRST_MAP = "novice_island"   # where new characters start (CharacterModel.current_map_id default)
MAPS = {
    # inside maps drawn from the client's files (tools/render_ro_map.py)
    "novice_academy_1f": {
        "name": "Novice Academy 1F", "level_range": "", "zone": "safe",
        "about": "The academy's ground floor: the auditorium, its pulpit and the cafeteria.",
        "town_image": "maps/iz_ac01.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Cafeteria", "kind": "area", "icon": "square", "x": 0.687, "y": 0.778},
            # behind the counter at the entrance
            {"name": "Reception", "kind": "area", "icon": "square", "x": 0.431, "y": 0.78},
            {"name": "Novice Island", "kind": "exit", "icon": "exit", "x": 0.431, "y": 0.809,
             "target": "novice_island", "direction": "South"},
            {"name": "Pulpit", "kind": "area", "icon": "square", "x": 0.429, "y": 0.258},
            {"name": "Hall Entrance", "kind": "area", "icon": "square", "x": 0.400, "y": 0.468},
            {"name": "Guard Post", "kind": "area", "icon": "square", "x": 0.356, "y": 0.468},
            {"name": "Armory", "kind": "area", "icon": "square", "x": 0.183, "y": 0.603},
            {"name": "Library", "kind": "area", "icon": "square", "x": 0.605, "y": 0.568},
            {"name": "Dormitory", "kind": "area", "icon": "square", "x": 0.271, "y": 0.765},
            {"name": "Training Field", "kind": "exit", "icon": "exit", "x": 0.466, "y": 0.163,
             "target": "training_field", "direction": "North"},
            # the two staircases, west first: the same order as the ways down in the 2F
            {"name": "Novice Academy 2F", "kind": "exit", "icon": "exit", "x": 0.379, "y": 0.839,
             "target": "novice_academy_2f", "direction": "West Stairs"},
            {"name": "Novice Academy 2F", "kind": "exit", "icon": "exit", "x": 0.478, "y": 0.839,
             "target": "novice_academy_2f", "direction": "East Stairs"},
        ],
        "npcs": [
            ("Academy Vendor", "npcs/academy_vendor.gif", "Cafeteria", "Welcome! I buy whatever you carry.", "vendor"),
            ("Trainer", "npcs/trainer.gif", "Pulpit", "Ready to train?"),
            ("Hostess", "npcs/hostess.gif", "Reception", "Welcome Adventurer! Here is the beginning of a great journey."),
            ("Chambermaid", "npcs/chambermaid.gif", "Dormitory", "The beds are made. Rest whenever you need to."),
            ("Library Master", "npcs/library_master.gif", "Library", "Quiet, please. There is much to learn in these books."),
            ("Kafra", "npcs/kafra.gif", "Hall Entrance", "Welcome! The Kafra Corporation is always at your service."),
            ("Weapon Maintainer", "npcs/weapon_maintainer.gif", "Armory", "A well kept blade is a blade you can trust."),
            ("Soldier", "npcs/soldier.gif", "Guard Post", "All is calm in the Academy. Carry on, Novice."),
        ],
        "monsters": [],   # spawn chances, in percent
        "navigation": ["novice_island", "training_field", "novice_academy_2f"],
    },
    # the upper floor: the hall with the two ways down, ten rooms and the great room, linked by portals of its own
    "novice_academy_2f": {
        "name": "Novice Academy 2F", "level_range": "", "zone": "safe",
        "about": "The academy's upper floor: the classrooms along the hall.",
        "town_image": "maps/iz_ac02.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Novice Academy 1F", "kind": "exit", "icon": "exit", "x": 0.436, "y": 0.903,
             "target": "novice_academy_1f", "direction": "West Stairs"},
            {"name": "Novice Academy 1F", "kind": "exit", "icon": "exit", "x": 0.51, "y": 0.903,
             "target": "novice_academy_1f", "direction": "East Stairs"},
        ],
        "npcs": [],
        "monsters": [],
        "navigation": ["novice_academy_1f"],
    },
    # the island around the academy, drawn by tools/render_scene.py; the Sailor waits by the boat
    "novice_island": {
        "name": "Novice Island", "level_range": "", "zone": "safe",
        "about": "A rocky crag with the academy at its heart. A boat waits at the foot of the cliff.",
        "town_image": "maps/novice_island.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Port", "kind": "area", "icon": "port", "x": 0.5, "y": 0.775},
            {"name": "Novice Academy 1F", "kind": "exit", "icon": "exit", "x": 0.5, "y": 0.5,
             "target": "novice_academy_1f", "direction": "North"},
        ],
        "npcs": [
            ("Sailor", "npcs/sailor.gif", "Port", "Let's go somewhere?", "sailor"),
        ],
        "monsters": [],   # spawn chances, in percent
        "navigation": ["novice_academy_1f"],
    },
    # the port city, drawn from the client's map files (tools/render_ro_map.py); reached by boat (core/ports.py)
    "izlude": {
        "name": "Izlude", "level_range": "", "zone": "safe",
        "about": "The port city south of Prontera.",
        "town_image": "maps/izlude.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Port", "kind": "area", "icon": "port", "x": 0.674, "y": 0.348},
        ],
        "npcs": [
            ("Sailor", "npcs/sailor.gif", "Port", "Let's go somewhere?", "sailor"),
        ],
        "monsters": [],   # spawn chances, in percent
        "navigation": [],
    },
    # an outdoor scenery drawn by tools/render_scene.py: the hunting ground, reached from beside the Trainer
    "training_field": {
        "name": "Training Field", "level_range": "1 - 10", "zone": "hostile_passive",
        "about": "A clearing in the woods where novices test themselves.",
        "town_image": "maps/clareira.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Training Post", "kind": "area", "icon": "square", "x": 0.57, "y": 0.6},
            {"name": "Novice Academy 1F", "kind": "exit", "icon": "exit", "x": 0.5, "y": 0.68,
             "target": "novice_academy_1f", "direction": "South"},
            {"name": "Training Field 2", "kind": "exit", "icon": "exit", "x": 0.5, "y": 0.2,
             "target": "training_field_2", "direction": "North"},
        ],
        "npcs": [
            ("Trainer", "npcs/trainer.gif", "Training Post", "Show me what you have learned."),
        ],
        "monsters": [("Poring", 40), ("Pupa", 10), ("Lunatic", 30), ("Fabre", 20)],   # spawn chances, in percent
        "navigation": ["novice_academy_1f", "training_field_2"],
    },
    # the second hunting ground (tools/render_scene.py), reached from the first
    "training_field_2": {
        "name": "Training Field 2", "level_range": "1 - 10", "zone": "hostile_passive",
        "about": "An open field crossed by a dirt path.",
        "town_image": "maps/clareira_2.jpg",
        "background_image": "maps/backgrounds/forest.jpg",
        "places": [
            {"name": "Training Field", "kind": "exit", "icon": "exit", "x": 0.6, "y": 0.75,
             "target": "training_field", "direction": "South"},
        ],
        "npcs": [
        ],
        "monsters": [("Poring", 60), ("Wilow", 30), ("Picky", 10)],   # spawn chances, in percent
        "navigation": ["training_field"],
    },
}


def upsert(instance, values: dict) -> None:
    for field, value in values.items():
        setattr(instance, field, value)


async def seed() -> None:
    import models.__all_models
    async with engine.begin() as conn:
        # the first items table (kind/equip_type, placeholder starter items) is replaced by the typed catalogue:
        # drop it and the items characters carried, create_all below builds the new one
        sqlite = conn.dialect.name == "sqlite"
        if sqlite and "kind" in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(items)")).fetchall()]:
            await conn.exec_driver_sql("DELETE FROM character_items")
            await conn.exec_driver_sql("DROP TABLE items")
        await conn.run_sync(DBBaseModel.metadata.create_all)
        await conn.run_sync(add_missing_columns)
        if sqlite:   # older SQLite files are migrated in place; Postgres is created fresh by create_all above
            # monsters used to store a GIF in "image"; drop it from older databases (keeps characters)
            columns = [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(monsters)")).fetchall()]
            if "image" in columns:
                await conn.exec_driver_sql("ALTER TABLE monsters DROP COLUMN image")
            if "level" not in columns:
                await conn.exec_driver_sql("ALTER TABLE monsters ADD COLUMN level INTEGER NOT NULL DEFAULT 1")
            if "base_exp" not in columns:
                await conn.exec_driver_sql("ALTER TABLE monsters ADD COLUMN base_exp INTEGER NOT NULL DEFAULT 0")
            # maps gained "town_image" (the town map under the location's art)
            if "drop_rate" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(monster_drops)")).fetchall()]:
                # each monster has its own chance for an item: start from the item's rate
                await conn.exec_driver_sql("ALTER TABLE monster_drops ADD COLUMN drop_rate FLOAT NOT NULL DEFAULT 0")
                await conn.exec_driver_sql("UPDATE monster_drops SET drop_rate = "
                                           "(SELECT drop_rate FROM items WHERE items.id = monster_drops.item_id)")
            if "travel_seconds" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(map_places)")).fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE map_places ADD COLUMN travel_seconds INTEGER NOT NULL DEFAULT 0")
            if "town_image" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(maps)")).fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE maps ADD COLUMN town_image VARCHAR")
            # maps gained "background_image" (the picture behind the map screen)
            if "background_image" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(maps)")).fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE maps ADD COLUMN background_image VARCHAR")
            # maps gained "parent_map_id" (buildings point to the map they stand in)
            if "parent_map_id" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(maps)")).fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE maps ADD COLUMN parent_map_id VARCHAR REFERENCES maps(id)")
            # the map screen has no cover art any more: drop its columns from older databases
            for old_column in ("art_position_y", "image"):
                if old_column in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(maps)")).fetchall()]:
                    await conn.exec_driver_sql(f"ALTER TABLE maps DROP COLUMN {old_column}")
            # the number of monsters of a hunt is now rolled for every hunt (core/battle_rules.py): drop the per-map column
            map_columns = [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(maps)")).fetchall()]
            if "spawn_rate" in map_columns:
                await conn.exec_driver_sql("ALTER TABLE maps DROP COLUMN spawn_rate")
            # maps gained "zone"; npcs gained their area ("place_id") and a "greeting"
            if "zone" not in map_columns:
                await conn.exec_driver_sql("ALTER TABLE maps ADD COLUMN zone VARCHAR(30) NOT NULL DEFAULT 'safe'")
            npc_columns = [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(npcs)")).fetchall()]
            if "place_id" not in npc_columns:
                await conn.exec_driver_sql("ALTER TABLE npcs ADD COLUMN place_id INTEGER REFERENCES map_places(id)")
            if "role" not in npc_columns:
                await conn.exec_driver_sql("ALTER TABLE npcs ADD COLUMN role VARCHAR(30)")
            if "greeting" not in npc_columns:
                await conn.exec_driver_sql("ALTER TABLE npcs ADD COLUMN greeting TEXT NOT NULL DEFAULT ''")
            # items gained a selling price (zeny)
            if "sell_price" not in [row[1] for row in (await conn.exec_driver_sql("PRAGMA table_info(items)")).fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE items ADD COLUMN sell_price INTEGER NOT NULL DEFAULT 0")
            # zeny used to be Numeric(10, 2): round any value with decimals to a whole number
            await conn.exec_driver_sql("UPDATE characters SET zeny = CAST(ROUND(zeny) AS INTEGER) "
                                       "WHERE typeof(zeny) != 'integer'")

    async with Session() as db:
        # 0) items (the ones no longer in ITEMS are removed, from the bags too)
        for item_id, data in ITEMS.items():
            item = await db.get(ItemModel, item_id)
            if item is None:
                item = ItemModel(id=item_id)
                db.add(item)
            if item.sell_price is None:   # a new item starts at 0z; prices set in the panel survive a re-seed
                item.sell_price = CARD_SELL_PRICE if item_id.endswith("_card") else 0
            upsert(item, data)
        await db.flush()
        # items taken out of the catalogue leave the game: from the bags too
        old_items = select(ItemModel.id).where(ItemModel.id.not_in(ITEMS))
        await db.execute(delete(MonsterDropModel).where(MonsterDropModel.item_id.in_(old_items)))
        await db.execute(delete(CharacterItemModel).where(CharacterItemModel.item_id.in_(old_items)))
        await db.execute(delete(ItemModel).where(ItemModel.id.not_in(ITEMS)))
        await db.flush()

        # 1) skills
        skill_ids = {}
        for name, data in SKILLS.items():
            skill = (await db.execute(select(SkillModel).where(SkillModel.name == name))).scalar_one_or_none()
            if skill is None:
                skill = SkillModel(name=name)
                db.add(skill)
            upsert(skill, data)
            await db.flush()
            skill_ids[name] = skill.id

        # 2) jobs (the skill list is always rewritten)
        for name, data in JOBS.items():
            data = dict(data)
            skills = data.pop("skills")
            job = await db.get(JobModel, name)
            if job is None:
                job = JobModel(name=name)
                db.add(job)
            upsert(job, data)
            await db.execute(delete(JobSkillModel).where(JobSkillModel.job_name == name))
            for slot, skill_name in enumerate(skills):
                db.add(JobSkillModel(job_name=name, skill_id=skill_ids[skill_name], slot=slot))
        await db.flush()

        # 3) monsters
        monster_ids = {}
        for name, data in MONSTERS.items():
            data = dict(data)
            skills = data.pop("skills", [])
            drops = data.pop("drops", [])
            monster = (await db.execute(select(MonsterModel).where(MonsterModel.name == name))).scalar_one_or_none()
            if monster is None:
                monster = MonsterModel(name=name)
                db.add(monster)
            upsert(monster, data)
            await db.flush()
            monster_ids[name] = monster.id
            await db.execute(delete(MonsterSkillModel).where(MonsterSkillModel.monster_id == monster.id))
            for slot, skill_name in enumerate(skills):
                db.add(MonsterSkillModel(monster_id=monster.id, skill_id=skill_ids[skill_name], slot=slot))
            await db.execute(delete(MonsterDropModel).where(MonsterDropModel.monster_id == monster.id))
            for drop in drops:   # an item id (the item's default rate) or (item id, this monster's rate in percent)
                item_id, rate = (drop, ITEMS[drop]["drop_rate"]) if isinstance(drop, str) else drop
                db.add(MonsterDropModel(monster_id=monster.id, item_id=item_id, drop_rate=rate))
        await db.flush()

        # 4) maps and monster spawns (the spawn list is always rewritten, so a map's monsters follow MAPS)
        for map_id, data in MAPS.items():
            values = {"name": data["name"], "level_range": data["level_range"], "about": data["about"],
                      "zone": data.get("zone", "safe"), "town_image": data.get("town_image"),
                      "background_image": data.get("background_image")}
            existing = await db.get(MapModel, map_id)
            if existing:
                upsert(existing, values)
            else:
                db.add(MapModel(id=map_id, **values))
            await db.execute(delete(MapMonsterModel).where(MapMonsterModel.map_id == map_id))
            for name, rate in data["monsters"]:
                db.add(MapMonsterModel(map_id=map_id, monster_id=monster_ids[name], spawn_rate=rate))
        await db.flush()
        # parents are linked once every map exists (Postgres checks the foreign key row by row, SQLite does not)
        for map_id, data in MAPS.items():
            (await db.get(MapModel, map_id)).parent_map_id = data.get("parent")
        await db.flush()

        # 5) places and npcs, always rewritten (after all maps exist: exits point to other maps)
        for map_id, data in MAPS.items():
            await db.execute(delete(NpcModel).where(NpcModel.map_id == map_id))
            await db.execute(delete(MapPlaceModel).where(MapPlaceModel.map_id == map_id))
            area_ids = {}
            for slot, place in enumerate(data.get("places", [])):
                row = MapPlaceModel(map_id=map_id, name=place["name"], kind=place["kind"], icon=place["icon"],
                                    x=place["x"], y=place["y"], slot=slot, direction=place.get("direction"),
                                    target_map_id=place.get("target"))
                db.add(row)
                await db.flush()
                if place["kind"] == "area":
                    area_ids.setdefault(place["name"], row.id)
            for name, image, area, greeting, *role in data["npcs"]:
                db.add(NpcModel(map_id=map_id, name=name, image=image, place_id=area_ids.get(area), greeting=greeting,
                                role=role[0] if role else None))   # no area = indoor map
        await db.flush()

        # 6) connections (after all maps exist)
        for map_id, data in MAPS.items():
            for target in data["navigation"]:
                if await db.get(MapConnectionModel, (map_id, target)) is None:
                    db.add(MapConnectionModel(from_map_id=map_id, to_map_id=target))

        # 7) characters: their level follows their total EXP (the level table may have changed) and the map name
        #    they carry is kept in sync with the map's current name
        map_names = {map_id: data["name"] for map_id, data in MAPS.items()}
        # maps no longer in MAPS are removed; whoever was in one starts again at the first map
        for old in (await db.execute(select(MapModel).where(MapModel.id.not_in(list(MAPS))))).scalars().all():
            await db.execute(update(CharacterModel).where(CharacterModel.current_map_id == old.id)
                             .values(current_map_id=FIRST_MAP, current_map=MAPS[FIRST_MAP]["name"]))
            await db.execute(delete(NpcModel).where(NpcModel.map_id == old.id))
            await db.execute(delete(MapMonsterModel).where(MapMonsterModel.map_id == old.id))
            await db.execute(delete(MapPlaceModel).where((MapPlaceModel.map_id == old.id) | (MapPlaceModel.target_map_id == old.id)))
            await db.execute(delete(MapConnectionModel).where((MapConnectionModel.from_map_id == old.id) | (MapConnectionModel.to_map_id == old.id)))
            await db.execute(update(MapModel).where(MapModel.parent_map_id == old.id).values(parent_map_id=None))
            db.expunge(old)
            await db.execute(delete(MapModel).where(MapModel.id == old.id))
        await db.flush()
        # bags are split in one tab per item type: an item sitting in another type's tab (or in a slot that no longer
        # exists) goes to the first free slot of its own tab
        items_by_id = {item.id: item for item in (await db.execute(select(ItemModel))).scalars().all()}
        carried = (await db.execute(select(CharacterItemModel).order_by(CharacterItemModel.id))).scalars().all()
        by_character = {}
        for entry in carried:
            by_character.setdefault(entry.character_id, []).append(entry)
        for entries in by_character.values():
            occupied = {entry.slot for entry in entries}
            for entry in entries:
                if not entry.slot.startswith("bag_"):
                    continue
                item_type = items_by_id[entry.item_id].type
                if can_hold(entry.slot, item_type):
                    continue
                occupied.discard(entry.slot)
                entry.slot = free_bag_slot(occupied, item_type) or entry.slot
                occupied.add(entry.slot)
        for character in (await db.execute(select(CharacterModel))).scalars().all():
            character.current_map = map_names.get(character.current_map_id, character.current_map)
            character.exp = min(character.exp, MAX_EXP)
            character.level = level_for_exp(character.exp)
        await db.commit()
    print("Items, skills, jobs, monsters and maps seeded.")


if __name__ == "__main__":
    asyncio.run(seed())
