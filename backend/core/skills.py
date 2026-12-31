"""Skill catalogue and what each skill does (docs/skills.md). Pure data and functions: no database.

The `skills` table holds AP cost, damage, range, icon and description; how a skill behaves is looked up here by its
name, and a name that is not listed is a plain attack on one enemy."""

# targets: "enemy" one monster in range; "area" every monster around the caster; "self" the caster; "ally" the caster
# or a companion in range; "allies" the whole party; "ground" a free tile in range; "passive" never cast
TARGETS = {
    "Magnum Break": "area",
    "Endure": "self",
    "Sword Mastery": "passive",
    "Two-Handed Sword Mastery": "passive",
    "Increase HP Recovery": "passive",
    "Fire Wall": "ground",
    "Safety Wall": "self",
    "Heal": "ally",
    "Increase AGI": "ally",
    "Blessing": "ally",
    "Angelus": "allies",
    "Aqua Benedicta": "ally",
    "Improve Concentration": "self",
    "Owl's Eye": "passive",
    "Vulture's Eye": "passive",
    "Hiding": "self",
    "Back Slide": "self",
    "Detoxify": "ally",
    "Double Attack": "passive",
    "Improve Dodge": "passive",
}

# spells: damage is a percent of the Magic Attack against the Magic Defense, they never miss and have no critical, and
# they reach any tile within their range (not only the ones in a straight line)
SPELLS = {"Fire Bolt", "Cold Bolt", "Lightning Bolt", "Soul Strike", "Frost Diver", "Fire Ball", "Fire Wall",
          "Thunderstorm", "Holy Light"}
SPLASH = {"Fire Ball": 1, "Thunderstorm": 2, "Arrow Shower": 1}   # also hits every enemy this close to the target
FREEZE = "Frost Diver"                        # the monster hit loses its next turn
FIRE_WALL_WIDTH = 1                           # tiles to each side of the chosen one (a wall of 3)
SAFETY_WALL_BLOCKS = 2                        # physical blows stopped at level 1, while the hero stays on the tile

# temporary effects a skill leaves on its target, for DURATION rounds (casting again starts the count over)
DURATION = 3
EFFECT_SKILLS = ("Provoke", "Endure", "Safety Wall", "Increase AGI", "Blessing", "Angelus", "Aqua Benedicta",
                 "Improve Concentration", "Hiding")
HEALING = ("Heal", "Detoxify")   # give HP back at once
PROVOKE_ATTACK = 1.1         # a provoked monster hits 10% harder (what it takes extra grows with the level)

# passive bonuses; "weapons" = only while holding one of these item types
MASTERIES = {
    "Sword Mastery": {"weapons": {"Sword", "Dagger"}},
    "Two-Handed Sword Mastery": {"weapons": {"Two-Handed Sword"}},
}
HP_RECOVERY_SHARE = 100   # Increase HP Recovery also adds Max HP / this to the HP Regen

# a bow shoots at any tile this close (manhattan); other weapons only hit straight ahead
BOW_RANGE = 4
BOW_SKILLS = ("Basic Attack", "Double Strafe", "Arrow Shower")
NEEDS_BOW = ("Double Strafe", "Arrow Shower")
STRIKES = {"Double Strafe": 2}   # blows of one use
POISON = "Envenom"               # the monster hit loses HP as each of its turns starts
STEAL = "Steal"
SLIDE_TILES = 3                  # how far Back Slide goes

# ---------- skill levels ----------
# A character learns and raises skills with points, 1 per level above the first; a skill at level 0 cannot be used.
MAX_SKILL_LEVEL = 10
SKILL_POINTS_PER_LEVEL = 1
INNATE = {"Basic Attack"}   # always known, never levelled
# what the extra AP from ASPD pays for, besides walking: it is kept apart so AGI does not feed spells
BONUS_AP_SKILLS = {"Basic Attack"}


def total_skill_points(character_level: int) -> int:
    return SKILL_POINTS_PER_LEVEL * (character_level - 1)


def damage_at(base: int, level: int) -> int:
    """Each level above the first adds 10% of the level 1 damage"""
    return base * (10 + max(level, 1) - 1) // 10


def bonus_at(name: str, level: int) -> int | None:
    """The number of the skills that do something else than damage, at this level (from 1)"""
    step = max(level, 1) - 1
    if name == "Provoke":
        return 20 + 2 * step                 # % more damage taken by the monster
    if name == "Endure":
        return 25 + 5 * step                 # Defense
    if name == "Safety Wall":
        return SAFETY_WALL_BLOCKS + step // 3   # blows stopped
    if name in MASTERIES:
        return 10 + 4 * step                 # Attack
    if name == "Increase HP Recovery":
        return 5 + 2 * step                  # HP Regen
    if name == "Increase AGI":
        return 8 + 3 * step                  # Flee (and 1 more AP a turn)
    if name == "Blessing":
        return 10 + 2 * step                 # % of Attack and Magic Attack, and Hit
    if name == "Angelus":
        return 10 + 4 * step                 # Defense of the party
    if name == "Aqua Benedicta":
        return 6 + 3 * step                  # HP a turn
    if name == "Improve Concentration":
        return 10 + 3 * step                 # Hit and Flee
    if name == "Owl's Eye":
        return 6 + 3 * step                  # Attack with a bow
    if name == "Vulture's Eye":
        return 1 + step // 4                 # tiles of range with a bow
    if name == "Hiding":
        return 1 + step // 4                 # rounds hidden
    if name == "Envenom":
        return 25 + 3 * step                 # % of Attack lost by the poisoned one each turn
    if name == "Steal":
        return 30 + 5 * step                 # % of chance
    if name == "Double Attack":
        return 15 + 4 * step                 # % of chance
    if name == "Improve Dodge":
        return 4 + 3 * step                  # Flee
    return None


def describe(name: str, base_damage: int, level: int) -> str:
    """What the skill does at this level, in one line (the Skills screen)"""
    bonus = bonus_at(name, level)
    if name == "Heal":
        return f"Restores {damage_at(base_damage, level)}% of Magic Attack as HP, plus 10"
    if name == "Detoxify":
        return f"Cures poison and restores {damage_at(base_damage, level)}% of Magic Attack as HP"
    if name == "Increase AGI":
        return f"+{bonus} Flee and 1 more AP a turn for {DURATION} rounds"
    if name == "Blessing":
        return f"+{bonus}% Attack and Magic Attack, +{bonus} Hit for {DURATION} rounds"
    if name == "Angelus":
        return f"+{bonus} Defense to the party for {DURATION} rounds"
    if name == "Aqua Benedicta":
        return f"+{bonus} HP at each turn for {DURATION} rounds"
    if name == "Improve Concentration":
        return f"+{bonus} Hit and Flee for {DURATION} rounds"
    if name == "Owl's Eye":
        return f"+{bonus} Attack with a bow"
    if name == "Vulture's Eye":
        return f"+{bonus} range with a bow"
    if name == "Hiding":
        return f"Unseen for {bonus} round(s), until you move or act"
    if name == "Back Slide":
        return f"Slides {SLIDE_TILES} tiles backwards"
    if name == "Envenom":
        return f"{damage_at(base_damage, level)}% of Attack, then {bonus}% of Attack a turn for {DURATION} rounds"
    if name == "Steal":
        return f"{bonus}% chance to steal an item"
    if name == "Double Attack":
        return f"{bonus}% chance to strike twice with a dagger"
    if name == "Improve Dodge":
        return f"+{bonus} Flee"
    if name == "Double Strafe":
        return f"2 arrows of {damage_at(base_damage, level)}% of Attack"
    if name == "Provoke":
        return f"The monster takes {bonus}% more damage"
    if name == "Endure":
        return f"+{bonus} Defense for {DURATION} rounds"
    if name == "Safety Wall":
        return f"Stops the next {bonus} blows"
    if name in MASTERIES:
        return f"+{bonus} Attack"
    if name == "Increase HP Recovery":
        return f"+{bonus} HP, plus 1% of Max HP, every 5 s sitting"
    text = f"{damage_at(base_damage, level)}% of {'Magic Attack' if name in SPELLS else 'Attack'}"
    return f"{text}, freezes" if name == FREEZE else text

# the catalogue entries (seed_data.py and core/classes.py use them)
BASIC_ATTACK = {"ap_cost": 2, "damage": 100, "range": 1, "icon": "skills/Basic Attack.png",
    "description": "A plain strike with whatever the adventurer holds. Hits one enemy on the next tile."}


SWORDMAN_SKILLS = {
    "Bash": {"ap_cost": 3, "damage": 200, "range": 1, "icon": "skills/Bash.png",
        "description": "A crushing blow on one enemy on the next tile."},
    "Magnum Break": {"ap_cost": 3, "damage": 150, "range": 1, "icon": "skills/Magnum Break.png",
        "description": "A burst of fire that hits every enemy around you, diagonals included."},
    "Provoke": {"ap_cost": 2, "damage": 0, "range": 4, "icon": "skills/Provoke.png",
        "description": "Taunts one enemy for 3 rounds: it comes after you, hits 10% harder and takes more damage."},
    "Endure": {"ap_cost": 2, "damage": 0, "range": 0, "icon": "skills/Endure.png",
        "description": "You brace yourself: more Defense for 3 rounds."},
    "Sword Mastery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Sword Mastery.png",
        "description": "Passive: more Attack while holding a one-handed sword or a dagger."},
    "Two-Handed Sword Mastery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Two-Handed Sword Mastery.png",
        "description": "Passive: more Attack while holding a two-handed sword."},
    "Increase HP Recovery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Increase HP Recovery.png",
        "description": "Passive: sitting recovers more HP, plus 1% of your Max HP, every 5 seconds."},
}


MAGE_SKILLS = {
    "Fire Bolt": {"ap_cost": 3, "damage": 160, "range": 4, "icon": "skills/Fire Bolt.png",
        "description": "A bolt of fire falls on one enemy."},
    "Cold Bolt": {"ap_cost": 3, "damage": 160, "range": 4, "icon": "skills/Cold Bolt.png",
        "description": "A bolt of ice falls on one enemy."},
    "Lightning Bolt": {"ap_cost": 3, "damage": 160, "range": 4, "icon": "skills/Lightning Bolt.png",
        "description": "Lightning strikes one enemy."},
    "Soul Strike": {"ap_cost": 3, "damage": 180, "range": 3, "icon": "skills/Soul Strike.png",
        "description": "Spirits fly into one enemy."},
    "Frost Diver": {"ap_cost": 3, "damage": 100, "range": 3, "icon": "skills/Frost Diver.png",
        "description": "Ice runs to one enemy and freezes it: it loses its next turn."},
    "Fire Ball": {"ap_cost": 4, "damage": 130, "range": 4, "icon": "skills/Fire Ball.png",
        "description": "A ball of fire that bursts on one enemy and everyone on the tiles around it."},
    "Fire Wall": {"ap_cost": 3, "damage": 80, "range": 3, "icon": "skills/Fire Wall.png",
        "description": "A wall of fire, 3 tiles wide, for 3 rounds: a monster walking into it is burnt and stopped."},
    "Thunderstorm": {"ap_cost": 5, "damage": 120, "range": 4, "icon": "skills/Thunderstorm.png",
        "description": "A storm that hits one enemy and everyone up to 2 tiles around it."},
    "Safety Wall": {"ap_cost": 2, "damage": 0, "range": 0, "icon": "skills/Safety Wall.png",
        "description": "A pillar under you stops the next blows, for 3 rounds or until you leave the tile."},
}


def _skill(name: str, ap_cost: int, damage: int, reach: int, description: str) -> dict:
    return {"ap_cost": ap_cost, "damage": damage, "range": reach, "icon": f"skills/{name}.png", "description": description}


ACOLYTE_SKILLS = {name: _skill(name, *values) for name, *values in (
    ("Heal", 3, 150, 4, "Restores the HP of yourself or a companion."),
    ("Holy Light", 3, 125, 4, "A ray of holy light strikes one enemy."),
    ("Blessing", 2, 0, 4, "Blesses yourself or a companion: harder, surer blows and spells."),
    ("Increase AGI", 2, 0, 4, "Yourself or a companion moves faster: more Flee and more AP."),
    ("Angelus", 3, 0, 0, "A hymn that guards the whole party: more Defense."),
    ("Aqua Benedicta", 2, 0, 4, "Holy water on yourself or a companion: HP comes back turn after turn."),
)}


ARCHER_SKILLS = {name: _skill(name, *values) for name, *values in (
    ("Double Strafe", 3, 90, 4, "Two arrows at once into one enemy. Needs a bow."),
    ("Arrow Shower", 4, 100, 4, "A rain of arrows on one enemy and everyone around it. Needs a bow."),
    ("Improve Concentration", 2, 0, 0, "You steady yourself: more Hit and Flee for 3 rounds."),
    ("Owl's Eye", 0, 0, 0, "Passive: more Attack while holding a bow."),
    ("Vulture's Eye", 0, 0, 0, "Passive: the bow reaches farther."),
)}


THIEF_SKILLS = {name: _skill(name, *values) for name, *values in (
    ("Envenom", 3, 120, 1, "A poisoned blow on the next tile: the enemy keeps losing HP."),
    ("Steal", 2, 0, 1, "Takes one of the items an enemy on the next tile carries."),
    ("Hiding", 2, 0, 0, "You vanish: monsters cannot find you until you move or act."),
    ("Back Slide", 2, 0, 0, "Slides away from whoever you are facing."),
    ("Detoxify", 2, 40, 1, "Cures the poison of yourself or a companion."),
    ("Double Attack", 0, 0, 0, "Passive: a dagger's Basic Attack may strike twice."),
    ("Improve Dodge", 0, 0, 0, "Passive: more Flee."),
)}


# the classes with skills of their own, in the order of their hotkeys
CLASS_SKILLS = {"Swordman": SWORDMAN_SKILLS, "Mage": MAGE_SKILLS, "Acolyte": ACOLYTE_SKILLS, "Archer": ARCHER_SKILLS,
                "Thief": THIEF_SKILLS}
ALL_SKILLS = {name: data for skills in CLASS_SKILLS.values() for name, data in skills.items()}
PASSIVES = {name for name, target in TARGETS.items() if target == "passive"}


def target_of(name: str) -> str:
    return TARGETS.get(name, "enemy")


def apply_passives(stats: dict, learned: dict[str, int], weapon_types: set[str]) -> dict:
    """The derived values with the learned passive skills added (learned: name -> level; weapon_types: what is in the
    hands)"""
    stats = dict(stats)
    for name, level in learned.items():
        mastery = MASTERIES.get(name)
        if mastery and mastery["weapons"] & weapon_types:
            stats["attack"] += bonus_at(name, level)
    if "Owl's Eye" in learned and "Bow" in weapon_types:
        stats["attack"] += bonus_at("Owl's Eye", learned["Owl's Eye"])
    if "Improve Dodge" in learned:
        stats["flee"] += bonus_at("Improve Dodge", learned["Improve Dodge"])
    if "Increase HP Recovery" in learned:
        level = learned["Increase HP Recovery"]
        stats["hp_regen"] += bonus_at("Increase HP Recovery", level) + stats["max_hp"] // HP_RECOVERY_SHARE
    return stats
