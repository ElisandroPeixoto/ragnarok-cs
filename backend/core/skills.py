"""Skill catalogue and what each skill does (docs/skills.md). Pure data and functions: no database.

The `skills` table holds AP cost, damage, range, icon and description; how a skill behaves is looked up here by its
name, and a name that is not listed is a plain attack on one enemy."""

# targets: "enemy" one monster in range; "area" every monster around the caster; "self" the caster; "ground" a free
# tile in range; "passive" never cast
TARGETS = {
    "Magnum Break": "area",
    "Endure": "self",
    "Sword Mastery": "passive",
    "Two-Handed Sword Mastery": "passive",
    "Increase HP Recovery": "passive",
    "Fire Wall": "ground",
    "Safety Wall": "self",
    "Increase SP Recovery": "passive",
}

# spells: damage is a percent of the Magic Attack against the Magic Defense, they never miss and have no critical, and
# they reach any tile within their range (not only the ones in a straight line)
SPELLS = {"Fire Bolt", "Cold Bolt", "Lightning Bolt", "Soul Strike", "Frost Diver", "Fire Ball", "Fire Wall",
          "Thunderstorm"}
SPLASH = {"Fire Ball": 1, "Thunderstorm": 2}   # also hits every enemy this many tiles around the target
FREEZE = "Frost Diver"                        # the monster hit loses its next turn
FIRE_WALL_WIDTH = 1                           # tiles to each side of the chosen one (a wall of 3)
SAFETY_WALL_BLOCKS = 2                        # physical blows stopped while the hero stays on the tile
SP_RECOVERY_SHARE = 4                         # Increase SP Recovery: one extra AP every this many turns

# temporary effects a skill leaves on its target, for DURATION rounds (casting again starts the count over)
DURATION = 3
EFFECT_SKILLS = ("Provoke", "Endure", "Safety Wall")
PROVOKE_DAMAGE_TAKEN = 1.2   # a provoked monster takes 20% more damage
PROVOKE_ATTACK = 1.1         # and hits 10% harder
ENDURE_DEFENSE = 25          # Defense added while enduring

# passive bonuses; "weapons" = only while holding one of these item types
MASTERIES = {
    "Sword Mastery": {"attack": 10, "weapons": {"Sword", "Dagger"}},
    "Two-Handed Sword Mastery": {"attack": 10, "weapons": {"Two-Handed Sword"}},
}
HP_RECOVERY_FLAT = 5      # Increase HP Recovery: added to the HP Regen...
HP_RECOVERY_SHARE = 100   # ...plus Max HP / this

# the catalogue entries (seed_data.py and core/classes.py use them)
SWORDMAN_SKILLS = {
    "Bash": {"ap_cost": 3, "damage": 200, "range": 1, "icon": "skills/Bash.png",
        "description": "A crushing blow on one enemy on the next tile."},
    "Magnum Break": {"ap_cost": 3, "damage": 150, "range": 1, "icon": "skills/Magnum Break.png",
        "description": "A burst of fire that hits every enemy around you, diagonals included."},
    "Provoke": {"ap_cost": 2, "damage": 0, "range": 4, "icon": "skills/Provoke.png",
        "description": "Taunts one enemy for 3 rounds: it comes after you, hits 10% harder and takes 20% more damage."},
    "Endure": {"ap_cost": 2, "damage": 0, "range": 0, "icon": "skills/Endure.png",
        "description": "You brace yourself: +25 Defense for 3 rounds."},
    "Sword Mastery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Sword Mastery.png",
        "description": "Passive: +10 Attack while holding a one-handed sword or a dagger."},
    "Two-Handed Sword Mastery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Two-Handed Sword Mastery.png",
        "description": "Passive: +10 Attack while holding a two-handed sword."},
    "Increase HP Recovery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Increase HP Recovery.png",
        "description": "Passive: sitting recovers 5 more HP, plus 1% of your Max HP, every 5 seconds."},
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
        "description": "A pillar under you stops the next 2 blows, for 3 rounds or until you leave the tile."},
    "Increase SP Recovery": {"ap_cost": 0, "damage": 0, "range": 0, "icon": "skills/Increase SP Recovery.png",
        "description": "Passive: one extra AP every 4 turns."},
}


def target_of(name: str) -> str:
    return TARGETS.get(name, "enemy")


def apply_passives(stats: dict, skill_names: list[str], weapon_types: set[str]) -> dict:
    """The derived values with the passive skills added (weapon_types: what is in the hands)"""
    stats = dict(stats)
    for name in skill_names:
        mastery = MASTERIES.get(name)
        if mastery and mastery["weapons"] & weapon_types:
            stats["attack"] += mastery["attack"]
    if "Increase HP Recovery" in skill_names:
        stats["hp_regen"] += HP_RECOVERY_FLAT + stats["max_hp"] // HP_RECOVERY_SHARE
    return stats
