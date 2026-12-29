"""What the NPCs say (docs/quests.md), by (map id, NPC name): a list of short pages the player turns. `quest` is started
when the player reaches the end; once it is, the NPC says `again` instead. "{name}" is the character's name."""

from core.quests import QUESTS

DIALOGUES = {
    ("novice_academy_1f", "Hostess"): {
        "art": "npcs/art/hostess.webp",
        "quest": "first_steps",
        "pages": [
            "Welcome, {name}! It is a pleasure to have you at the Novice Academy.",
            "This island is where every Novice begins their journey. All the adventurers you will meet out in the world once stood right where you are.",
            "The Academy stands here on the island to prepare young Novices for what lies beyond its shores.",
            "Great warriors of Rune-Midgard have passed through these halls. Who knows? One day your name may be told among theirs.",
            "Take your time to get to know the place. When you feel ready, you will find the Trainer at the Pulpit, north of here.",
            "Let this be your first step: go and speak with the Trainer. Good luck!",
        ],
        "again": ["Welcome back, {name}. The Trainer is at the Pulpit, north of here."],
    },
}


def quest_marks(map_id: str, started: dict) -> dict[str, str]:
    """The quest icon beside the NPCs of a map: "offer" for one with a quest to give, "active" for those of a quest in
    progress (who gave it and who it sends the player to)"""
    started = started or {}
    marks = {quest["target"][1]: "active" for quest_id, quest in QUESTS.items()
             if quest_id in started and quest["target"][0] == map_id}
    for (dialogue_map, npc), dialogue in DIALOGUES.items():
        if dialogue_map == map_id:
            marks[npc] = "active" if dialogue["quest"] in started else "offer"
    return marks


def dialogue_for(map_id: str, npc: str, name: str, started: dict) -> dict | None:
    """The pages this character would hear now, and the quest reaching the end would start"""
    dialogue = DIALOGUES.get((map_id, npc))
    if dialogue is None:
        return None
    done = dialogue["quest"] in (started or {})
    pages = dialogue["again" if done else "pages"]
    return {"npc": npc, "art": dialogue["art"], "pages": [page.replace("{name}", name) for page in pages],
            "quest": None if done else dialogue["quest"]}
