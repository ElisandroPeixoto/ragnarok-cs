"""The equipment with a bonus and the Novice's first set (docs/inventario.md). The catalogue rows are in the items
table; what each piece adds is looked up here by item id, as the skills are by name. Nothing here touches the
database."""

# item id -> catalogue entry; seed_data.py uses them, and a database without them gets them when they are handed over
NOVICE_GEAR = {
    "freshman_hat": {"name": "Freshman Hat", "type": "Helmet", "job": "Novice", "drop_rate": 0, "sell_price": 0,
        "description": "The cap of a student of the Novice Academy. Only a Novice can wear it."},
    "cotton_shirt": {"name": "Cotton Shirt", "type": "Armor", "drop_rate": 0, "sell_price": 0,
        "description": "A simple cotton shirt, better than nothing."},
    "sandals": {"name": "Sandals", "type": "Boots", "drop_rate": 0, "sell_price": 0,
        "description": "Light sandals that let you move freely."},
    "hood": {"name": "Hood", "type": "Cape", "drop_rate": 0, "sell_price": 0,
        "description": "A plain hood that wards off a little magic."},
}

# item id -> derived value (core/attributes.derived) -> what the equipped piece adds to it
BONUSES = {"cotton_shirt": {"defense": 1}, "sandals": {"flee": 1}, "hood": {"magic_defense": 1}}


# how each derived value is called on the screens
STAT_NAMES = {"defense": "Defense", "magic_defense": "Magic Defense", "flee": "Flee"}


def bonus_lines(item_id: str) -> list[str]:
    """The item's bonuses as the details pop up lists them, apart from its description"""
    return [f"{STAT_NAMES[stat]} +{value}" for stat, value in BONUSES.get(item_id, {}).items()]


def gear_bonus(equipped_ids) -> dict[str, int]:
    """What the equipped items add, summed per derived value"""
    total: dict[str, int] = {}
    for item_id in equipped_ids:
        for stat, value in BONUSES.get(item_id, {}).items():
            total[stat] = total.get(stat, 0) + value
    return total
