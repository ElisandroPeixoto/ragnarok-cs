"""Skill catalogue and what each skill does (docs/skills.md). Pure data and functions: no database.

The `skills` table holds AP cost, damage, range, icon and description; how a skill behaves is looked up here by its
name, and a name that is not listed is a plain attack on one enemy."""

# targets: "enemy" one monster in range; "area" every monster around the caster; "self" the caster; "passive" never cast
TARGETS = {
    "Magnum Break": "area",
    "Endure": "self",
    "Sword Mastery": "passive",
    "Two-Handed Sword Mastery": "passive",
    "Increase HP Recovery": "passive",
}

# temporary effects a skill leaves on its target, for DURATION rounds (casting again starts the count over)
DURATION = 3
EFFECT_SKILLS = ("Provoke", "Endure")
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
