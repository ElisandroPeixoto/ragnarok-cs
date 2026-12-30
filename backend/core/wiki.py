"""The Wiki's content (docs/wiki.md): for now, the classes and their skills. The sheets and skills come from the
game's own tables; only the texts are written here."""
from core.classes import FIRST_CLASSES
from core.skills import BASIC_ATTACK, MAGE_SKILLS, MASTERIES, SWORDMAN_SKILLS
from core.sprites import GENDERS, character_sheet

CLASSES = {
    "Novice": "Every adventurer of Rune-Midgard starts here. Novices have no calling yet: on the island of the Novice "
              "Academy they learn to fight, explore and survive before choosing the path they will follow.",
    "Swordman": "Warriors of the front line. Swordmen rely on strength and endurance, strike hard at close range and "
                "keep the enemy's attention on themselves.",
    "Mage": "Students of the elements. Mages are frail, but their spells reach from afar and can burn, freeze or "
            "strike several enemies at once.",
    "Archer": "Hunters with keen eyes and steady hands. Archers prefer to keep their distance and let their arrows "
              "do the work.",
    "Acolyte": "Servants of the church who walk the world to help others. Acolytes are known for their faith, their "
               "support of companions and their strength against the undead.",
    "Merchant": "Traders with a sharp mind for zeny. Merchants travel with their goods and can defend both them and "
                "themselves.",
    "Thief": "Quick and cunning. Thieves avoid blows rather than take them, and strike before the enemy is ready.",
    "Gunslinger": "Marksmen from distant lands who trust their firearms. Gunslingers fight at range, with style and "
                  "precision.",
    "Ninja": "Warriors of the shadows from Amatsu. Ninjas mix blades, throwing weapons and elemental arts.",
    "Taekwon Kid": "Young martial artists who fight with their feet. Taekwon Kids are agile and full of energy.",
    "Super Novice": "A Novice who never stopped learning. Super Novices chose no single path, and gather a little of "
                    "many of them.",
}

# the hair of each class's (male, female) characters
HEADS = {
    "Novice": (1, 1), "Swordman": (3, 3), "Mage": (5, 5), "Archer": (7, 7), "Acolyte": (9, 9), "Merchant": (11, 11),
    "Thief": (13, 13), "Gunslinger": (15, 15), "Ninja": (17, 17), "Taekwon Kid": (19, 19), "Super Novice": (21, 21),
}

_SKILLS = {"Basic Attack": BASIC_ATTACK, **SWORDMAN_SKILLS, **MAGE_SKILLS}
_PASSIVES = {*MASTERIES, "Increase HP Recovery", "Increase SP Recovery"}


def _skill(name: str) -> dict:
    data = _SKILLS[name]
    return {"name": name, "icon": data["icon"], "description": data["description"], "ap_cost": data["ap_cost"],
            "range": data["range"], "passive": name in _PASSIVES}


def classes() -> list[dict]:
    """Each class with its skills and a male and a female sprite"""
    entries = []
    for name, text in CLASSES.items():
        data = FIRST_CLASSES.get(name, {"sheet": "novice", "skills": ["Basic Attack"]})
        entries.append({
            "name": name,
            "description": text,
            "skills": [_skill(skill) for skill in data["skills"]],
            "characters": [{"gender": gender,
                            "sheet": character_sheet(data["sheet"], gender, hair)}
                           for gender, hair in zip(GENDERS, HEADS[name])],
        })
    return entries
