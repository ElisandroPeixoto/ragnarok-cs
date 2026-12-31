"""Columns added to tables that already exist (create_all only creates missing tables). Run at startup and by the seed,
on SQLite and on the hosted Postgres: each one is only added when it is missing."""
from sqlalchemy import inspect
from core.attributes import MONSTER_STATS, CLASS_MP, MONSTER_MP, DEFAULT_CLASS_MP, DEFAULT_MONSTER_MP

ADDED_COLUMNS = {
    "characters": {
        "gender": "VARCHAR(10) NOT NULL DEFAULT 'male'",
        "hair": "INTEGER NOT NULL DEFAULT 1",
        "sitting_since": "DOUBLE PRECISION",
        "skill_levels": "JSON NOT NULL DEFAULT '{}'",
        "party": "JSON NOT NULL DEFAULT '[]'",
        "quests": "JSON NOT NULL DEFAULT '{}'",
        **{f"stat_{name}": "INTEGER NOT NULL DEFAULT 1" for name in ("str", "agi", "vit", "int", "dex", "luk")},
    },
    "jobs": {
        "max_mp": f"INTEGER NOT NULL DEFAULT {DEFAULT_CLASS_MP}",
    },
    "monsters": {
        "max_mp": f"INTEGER NOT NULL DEFAULT {DEFAULT_MONSTER_MP}",
        "attack": "INTEGER NOT NULL DEFAULT 4",
        "magic_attack": "INTEGER NOT NULL DEFAULT 2",
        "long_range_attack": "INTEGER NOT NULL DEFAULT 2",
        "defense": "INTEGER NOT NULL DEFAULT 1",
        "magic_defense": "INTEGER NOT NULL DEFAULT 2",
        "hit": "INTEGER NOT NULL DEFAULT 2",
        "flee": "INTEGER NOT NULL DEFAULT 2",
        "critical": "DOUBLE PRECISION NOT NULL DEFAULT 1.3",
        "aspd": "INTEGER NOT NULL DEFAULT 1",
        "cast_reduction": "INTEGER NOT NULL DEFAULT 0",
        "hp_regen": "INTEGER NOT NULL DEFAULT 2",
    },
    "items": {
        "sell_price": "INTEGER NOT NULL DEFAULT 0",
        "job": "VARCHAR(255)",
    },
    "skills": {
        "description": "VARCHAR NOT NULL DEFAULT ''",
    },
}


# starting values of the monsters that existed before they had combat values of their own: max HP, then MONSTER_STATS
MONSTER_VALUES = {
    "Poring": (50, 4, 2, 2, 1, 2, 2, 2, 1.3, 1, 0, 2),
    "Lunatic": (45, 4, 2, 2, 1, 1, 3, 6, 2, 6, 0, 2),
    "Wilow": (55, 5, 6, 4, 5, 4, 3, 1, 1, 0, 0, 2),
    "Fabre": (65, 6, 3, 4, 3, 2, 4, 3, 1.3, 2, 0, 3),
    "Pupa": (80, 1, 1, 1, 10, 6, 2, 0, 0, 0, 0, 4),
    "Picky": (60, 6, 2, 4, 2, 2, 4, 6, 2, 5, 0, 3),
}


def _set_monster_values(connection) -> None:
    for name, (max_hp, *values) in MONSTER_VALUES.items():
        stats = dict(zip(MONSTER_STATS, values))
        attack = stats.pop("attack")
        assignments = ", ".join(f"{stat} = {value}" for stat, value in stats.items())
        connection.exec_driver_sql(f"UPDATE monsters SET {assignments} WHERE name = '{name}'")
        # max HP and attack could already be edited in the panel: only the untouched defaults change
        connection.exec_driver_sql(f"UPDATE monsters SET max_hp = {max_hp} WHERE name = '{name}' AND max_hp = 50")
        connection.exec_driver_sql(f"UPDATE monsters SET attack = {attack} WHERE name = '{name}' AND attack = 4")


# maps renamed after they were created: old name -> new name
RENAMED_MAPS = {"Training Clearing": "Training Field", "Training Clearing 2": "Training Field 2"}


# map ids renamed to follow the maps' names (the id is what the game's address shows): old id -> new id
RENAMED_MAP_IDS = {"training_grounds_1f": "novice_academy_1f", "training_clearing": "training_field",
                   "training_clearing_2": "training_field_2"}
MAP_REFERENCES = (("maps", "parent_map_id"), ("map_places", "map_id"), ("map_places", "target_map_id"), ("npcs", "map_id"),
                  ("map_monsters", "map_id"), ("map_connections", "from_map_id"), ("map_connections", "to_map_id"),
                  ("characters", "current_map_id"), ("battle_records", "map_id"))


def _rename_map_ids(connection, inspector) -> None:
    """A copy of the map takes the new id, everything that points to the old one moves to it, the old one goes
    (the foreign keys hold at every step, as Postgres checks them)"""
    if not inspector.has_table("maps"):
        return
    columns = [column["name"] for column in inspector.get_columns("maps") if column["name"] != "id"]
    listed = ", ".join(columns)
    for old, new in RENAMED_MAP_IDS.items():
        if not connection.exec_driver_sql(f"SELECT 1 FROM maps WHERE id = '{old}'").first():
            continue
        connection.exec_driver_sql(f"INSERT INTO maps (id, {listed}) SELECT '{new}', {listed} FROM maps WHERE id = '{old}'")
        for table, column in MAP_REFERENCES:
            if inspector.has_table(table):
                connection.exec_driver_sql(f"UPDATE {table} SET {column} = '{new}' WHERE {column} = '{old}'")
        connection.exec_driver_sql(f"DELETE FROM maps WHERE id = '{old}'")


def _rename_maps(connection, inspector) -> None:
    """The name is also copied to the exits' labels, the characters and the battle history"""
    for table, column in (("maps", "name"), ("map_places", "name"), ("characters", "current_map"),
                          ("battle_records", "map_name")):
        if inspector.has_table(table):
            for old, new in RENAMED_MAPS.items():
                connection.exec_driver_sql(f"UPDATE {table} SET {column} = '{new}' WHERE {column} = '{old}'")


def _set_mp(connection, table: str, values: dict[str, int]) -> None:
    for name, mp in values.items():
        connection.exec_driver_sql(f"UPDATE {table} SET max_mp = {mp} WHERE name = '{name}'")


def add_missing_columns(connection) -> None:
    """`connection` is a synchronous SQLAlchemy connection (use AsyncConnection.run_sync)"""
    inspector = inspect(connection)
    _rename_maps(connection, inspector)
    _rename_map_ids(connection, inspector)
    for table, columns in ADDED_COLUMNS.items():
        if not inspector.has_table(table):
            continue
        existing = {column["name"] for column in inspector.get_columns(table)}
        for name, definition in columns.items():
            if name not in existing:
                connection.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
        # data changes that come with a new column: after the ALTERs, they write to the columns just added
        if table == "skills" and "description" not in existing:
            # first start with attributes: a skill's damage becomes a percent of the attack, Basic Attack costs 2 AP
            connection.exec_driver_sql("UPDATE skills SET ap_cost = 2, damage = 100, description = "
                                       "'A plain strike with whatever the adventurer holds. Hits one enemy on the next tile.' WHERE name = 'Basic Attack'")
        if table == "monsters" and "attack" not in existing:
            connection.exec_driver_sql("UPDATE monsters SET max_ap = 3 WHERE max_ap = 2")
        if table == "monsters" and "defense" not in existing:
            _set_monster_values(connection)
        if table == "monsters" and "max_mp" not in existing:
            _set_mp(connection, table, MONSTER_MP)
        if table == "jobs" and "max_mp" not in existing:
            # first start with MP: AP stops paying for walking, so the classes' AP goes down to 4
            _set_mp(connection, table, CLASS_MP)
            connection.exec_driver_sql("UPDATE jobs SET max_ap = 4 WHERE max_ap = 5")
            if inspector.has_table("skills"):
                connection.exec_driver_sql("UPDATE skills SET description = REPLACE(description, 'more AP.', 'more MP.') "
                                           "WHERE name = 'Increase AGI'")
