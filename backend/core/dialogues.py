"""What the NPCs say (docs/quests.md), by (map id, NPC name): a list of short pages the player turns. `quest` is started
when the player reaches the end; once it is, the NPC says `again` instead. "{name}" is the character's name."""

from core.quests import QUESTS

# **name** is shown highlighted: the NPCs a line talks about
DIALOGUES = {
    ("novice_academy_1f", "Hostess"): {
        "art": "npcs/art/hostess.webp",
        "quest": "first_steps",
        "pages": [
            "Welcome, {name}! It is a pleasure to have you at the Novice Academy.",
            "This island is where every Novice begins their journey. All the adventurers you will meet out in the world once stood right where you are.",
            "The Academy stands here on the island to prepare young Novices for what lies beyond its shores.",
            "Great warriors of Rune-Midgard have passed through these halls. Who knows? One day your name may be told among theirs.",
            "Before your training begins, let me show you around. You will meet helpful people in every corner of the Academy.",
            "Need to rest? The **Chambermaid**, in the dormitory, offers a bed for 50z. A good rest restores all of your HP.",
            "The **Academy Vendor**, in the cafeteria, sells fruit to recover HP and buys what you bring back from your hunts in the Training Field.",
            "In the library, the **Library Master** will help you find the books that may be useful for your studies.",
            "Across the hall from the library, the **Weapon Maintainer** will provide weapons and equipment for your training.",
            "And the **Trainer** will guide you through everything you need to learn: the skills to fight and to hunt.",
            "Your first step is to speak with the **Trainer**, at the Pulpit north of here. He will take it from there.",
            "When your training is done, come back to me, and I will show you the next steps of your journey. Good luck!",
        ],
        "again": ["Welcome back, {name}. The **Trainer** is waiting for you at the Pulpit, north of here.",
                  "Come back to me once your training is done."],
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
