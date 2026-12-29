"""The quests (docs/quests.md). A character's are kept in `characters.quests` (quest id -> status); they are started by
an NPC's dialogue (core/dialogues.py). There are no objectives to track nor rewards yet."""

ACTIVE = "active"

QUESTS = {
    "first_steps": {
        "title": "First Steps",
        "giver": "Hostess",
        "description": "The Hostess welcomed you to the Novice Academy. Check that your Novice Knife is in your hand, "
                       "meet the Trainer at the Pulpit and try your first hunt in the Training Field, north of it.",
    },
}


def quest_log(started: dict) -> list[dict]:
    """A character's quests as the screen lists them"""
    return [{"id": quest_id, **QUESTS[quest_id], "status": status}
            for quest_id, status in (started or {}).items() if quest_id in QUESTS]
