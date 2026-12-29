"""What the NPCs say (docs/quests.md), by (map id, NPC name): a list of short pages the player turns. `quest` is started
when the player reaches the end; once it is, the NPC says `again` instead. "{name}" is the character's name."""

DIALOGUES = {
    ("novice_academy_1f", "Hostess"): {
        "art": "npcs/art/hostess.webp",
        "quest": "first_steps",
        "pages": [
            "Welcome to the Novice Academy, {name}! I am the Hostess, and I receive every adventurer who arrives here.",
            "Every great journey begins with small steps. At the Academy you can learn to fight before the world asks you to.",
            "First, look at your Inventory. Your Novice Knife should be in your hand: without a weapon, you cannot hunt.",
            "In the Cafeteria, the Academy Vendor buys whatever you bring back. At the Pulpit, north of here, you will find the Trainer.",
            "Past the Pulpit lies the Training Field. Click a group of monsters there and choose Hunt to start your first battle.",
            "If you get hurt, sit down and rest until you feel better. There is no shame in catching your breath.",
            "Let this be your first quest: First Steps. You will find it in your Quests. Good luck, adventurer!",
        ],
        "again": [
            "Welcome back, {name}. The Training Field is north, past the Pulpit.",
            "Keep your weapon in hand, and rest whenever you need to.",
        ],
    },
}


def dialogue_for(map_id: str, npc: str, name: str, started: dict) -> dict | None:
    """The pages this character would hear now, and the quest reaching the end would start"""
    dialogue = DIALOGUES.get((map_id, npc))
    if dialogue is None:
        return None
    done = dialogue["quest"] in (started or {})
    pages = dialogue["again" if done else "pages"]
    return {"npc": npc, "art": dialogue["art"], "pages": [page.replace("{name}", name) for page in pages],
            "quest": None if done else dialogue["quest"]}
