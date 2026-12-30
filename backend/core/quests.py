"""The quests (docs/quests.md). A character's are kept in `characters.quests`: quest id -> {"map": where it was
received, "pinned": shown on the map screen}. They are started by an NPC's dialogue (core/dialogues.py); giving one up
removes it, so the NPC offers it again. The objective is only a text: nothing tracks it, and there are no rewards yet."""

QUESTS = {
    "first_steps": {
        "title": "First Steps",
        "giver": "Hostess",
        "map": "Novice Academy 1F",   # where it is given
        "target": ("novice_academy_1f", "Trainer"),   # who it sends the player to: (map id, NPC name)
        "description": "The Hostess welcomed you to the Novice Academy and showed you around. Speak with the Trainer, "
                       "at the Pulpit of the Novice Academy 1F, and learn how to fight and hunt. When your training is "
                       "done, return to the Hostess for the next steps of your journey.",
        "objective": "Find the Trainer.",
    },
}


def new_entry(map_name: str) -> dict:
    return {"map": map_name, "pinned": True}   # a new quest is shown on the map at once


def entry_of(value) -> dict:
    """A quest saved by the first version is just its status, a text"""
    return value if isinstance(value, dict) else {}


def quest_log(started: dict) -> list[dict]:
    """A character's quests as the screens list them"""
    return [{"id": quest_id, **{key: value_ for key, value_ in QUESTS[quest_id].items() if key != "target"}, "status": "active",
             "map": entry_of(value).get("map") or QUESTS[quest_id]["map"],
             "pinned": bool(entry_of(value).get("pinned"))}
            for quest_id, value in (started or {}).items() if quest_id in QUESTS]
