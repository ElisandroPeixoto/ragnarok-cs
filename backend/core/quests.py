"""The quests (docs/quests.md). A character's are kept in `characters.quests`: quest id -> {"map": where it was
received, "pinned": shown on the map screen, "step": how far it went}. They are started by an NPC's dialogue (core/dialogues.py) and move to their next step at
the end of another's; giving one up removes it, so the NPC offers it again. The objective is only a text: nothing tracks it, and there are no rewards yet."""

QUESTS = {
    "first_steps": {
        "title": "First Steps",
        "giver": "Hostess",
        "map": "Novice Academy 1F",   # where it is given
        # in order: who each step sends the player to, as (map id, NPC name), the name of that map ("where") and what
        # the quest reads meanwhile. The screens count them ("1 of 2")
        "steps": [
            {"target": ("novice_academy_1f", "Trainer"), "where": "Novice Academy 1F",
             "objective": "Find the Trainer.",
             "description": "The Hostess welcomed you to the Novice Academy and showed you around. Speak with the "
                            "Trainer, at the Pulpit of the Novice Academy 1F, and learn how to fight and hunt. When "
                            "your training is done, return to the Hostess for the next steps of your journey."},
            {"target": ("novice_academy_1f", "Weapon Maintainer"), "where": "Novice Academy 1F",
             "objective": "Speak with the Weapon Maintainer.",
             "description": "The Trainer will guide your training, but first you need weapons. Speak with the Weapon "
                            "Maintainer, in the armory of the Novice Academy 1F, to receive your first equipment."},
            {"target": ("novice_academy_1f", "Trainer"), "where": "Novice Academy 1F",
             "objective": "Return to the Trainer.",
             "description": "The Weapon Maintainer gave you the Novice Knife and your first equipment. Return to the "
                            "Trainer, at the Pulpit of the Novice Academy 1F, to begin your training."},
        ],
    },
}


def new_entry(map_name: str) -> dict:
    return {"map": map_name, "pinned": True, "step": 0}   # a new quest is shown on the map at once


def entry_of(value) -> dict:
    """A quest saved by the first version is just its status, a text"""
    return value if isinstance(value, dict) else {}


def step_of(quest_id: str, value) -> int:
    return min(entry_of(value).get("step", 0), len(QUESTS[quest_id]["steps"]) - 1)


def current_step(quest_id: str, value) -> dict:
    return QUESTS[quest_id]["steps"][step_of(quest_id, value)]


def quest_log(started: dict) -> list[dict]:
    """A character's quests as the screens list them"""
    return [{"id": quest_id, "title": QUESTS[quest_id]["title"], "giver": QUESTS[quest_id]["giver"], "status": "active",
             "objective": current_step(quest_id, value)["objective"], "where": current_step(quest_id, value)["where"],
             "step": step_of(quest_id, value) + 1, "steps": len(QUESTS[quest_id]["steps"]),
             "description": current_step(quest_id, value)["description"],
             "map": entry_of(value).get("map") or QUESTS[quest_id]["map"],
             "pinned": bool(entry_of(value).get("pinned"))}
            for quest_id, value in (started or {}).items() if quest_id in QUESTS]
