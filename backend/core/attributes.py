"""Base attributes and everything derived from them (docs/atributos.md). Pure functions: no database."""

ATTRIBUTES = ("str", "agi", "vit", "int", "dex", "luk")
MIN_ATTRIBUTE = 1
MAX_ATTRIBUTE = 99
POINTS_PER_LEVEL = 3

BASE_HIT_CHANCE = 85               # percent, when HIT equals FLEE
MIN_HIT_CHANCE, MAX_HIT_CHANCE = 5, 95
CRITICAL_MULTIPLIER = 1.5
DAMAGE_VARIANCE = 0.05             # +-5%
AP_LEVELS = 10                     # every AP_LEVELS levels the character gains 1 base AP
ASPD_PER_AP = 50                   # every ASPD point charges 1/50 of an extra AP per turn
AP_CARRY = 2                       # unspent AP the hero takes into the next turn, ASPD's included

# MP: tiles walked per turn. Columns of the classes and the monsters (edited in the management panel); these are the
# starting values of those that are not the default
DEFAULT_CLASS_MP, DEFAULT_MONSTER_MP = 3, 2
CLASS_MP = {"Mage": 2, "Archer": 4, "Gunslinger": 4, "Taekwon Kid": 4, "Thief": 5, "Ninja": 5}
MONSTER_MP = {"Lunatic": 3, "Picky": 3, "Pupa": 0}


# combat values a monster has of its own, besides max HP (edited in the management panel). The character's are derived
MONSTER_STATS = ("attack", "magic_attack", "long_range_attack", "defense", "magic_defense", "hit", "flee", "critical",
                 "aspd", "cast_reduction", "hp_regen")


def total_points(level: int) -> int:
    return POINTS_PER_LEVEL * (level - 1)


def spent_points(attributes: dict) -> int:
    return sum(attributes[name] - MIN_ATTRIBUTE for name in ATTRIBUTES)


def max_hp(level: int, vit: int) -> int:
    return (40 + 10 * level) * (100 + vit) // 100


def base_ap(job_ap: int, level: int) -> int:
    """AP a character starts every turn with: the class's AP plus 1 for every AP_LEVELS levels"""
    return job_ap + level // AP_LEVELS


def derived(level: int, attributes: dict) -> dict:
    """The 12 derived values. Equipment and weapons add nothing yet."""
    strength, agi, vit, intelligence, dex, luk = (attributes[name] for name in ATTRIBUTES)
    hp = max_hp(level, vit)
    base = 9 + level // 4
    return {
        "max_hp": hp,
        "hp_regen": 2 + vit // 5 + hp // 200,       # per rest tick (core/rest.py)
        "aspd": agi + dex // 4,
        "defense": vit + agi // 5 + level // 4,
        "magic_defense": intelligence + vit // 5 + dex // 5 + level // 4,
        "attack": base + strength + (strength // 10) ** 2 + dex // 5 + luk // 5,
        "magic_attack": base + intelligence + (intelligence // 7) ** 2 + dex // 5 + luk // 5,
        "long_range_attack": base + dex + (dex // 10) ** 2 + strength // 5 + luk // 5,
        "cast_reduction": min(100, (2 * dex + intelligence) * 100 // 300),   # percent
        "critical": round(1 + luk * 0.3, 1),        # percent, before the target's LUK
        "hit": level + dex + luk // 5,
        "flee": level + agi + luk // 5,
    }


def hit_chance(hit: int, flee: int) -> int:
    return max(MIN_HIT_CHANCE, min(MAX_HIT_CHANCE, BASE_HIT_CHANCE + hit - flee))


def damage_after_defense(attack: float, defense: int) -> int:
    """Rounded to the nearest whole number, never below 1"""
    return max(1, int(attack * 100 / (100 + defense) + 0.5))
