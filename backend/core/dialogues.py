"""What the NPCs say (docs/quests.md), by (map id, NPC name): a list of short pages the player turns. `quest` is started
when the player reaches the end; once it is, the NPC says `again` instead. "{name}" is the character's name."""

from core.quests import QUESTS, current_step, step_of

# **name** is shown highlighted: the NPCs a line talks about
# The Sailor has no quest; the client offers to talk or to travel (the destinations are core/ports.py)
_SAILOR = {"art": "npcs/art/sailor.webp", "quest": None}

DIALOGUES = {
    # no quest; the client offers to talk or to sleep (core/inn.py)
    ("novice_academy_1f", "Chambermaid"): {"art": "npcs/art/chambermaid.webp", "quest": None, "pages": [
        "Welcome to the dormitory, {name}. I look after the beds of the academy's students.",
        "A tired Novice learns nothing, you know. A good night of sleep restores all of your HP.",
        "It costs 50z, to keep the sheets clean and the lamps lit.",
        "And if you are short on zeny, you can always sit down and rest. It just takes longer.",
    ]},
    ("novice_island", "Sailor"): {**_SAILOR, "pages": [
        "Ahoy, {name}! Welcome to Novice Island. So you came to become an adventurer, did you?",
        "Then your first stop is the **Novice Academy**. Follow the path north from here and you cannot miss it.",
        "Once inside, speak with the **Hostess**. She stands behind the counter at the entrance.",
        "She will tell you all about the Academy and help you take your first steps. Off you go!",
        "And when you are ready to see the world, come back to me. My boat sails to Izlude and Alberta.",
    ]},
    ("izlude", "Sailor"): {**_SAILOR, "pages": [
        "Back on the docks, {name}? Izlude never sleeps: there is always a ship coming or going.",
        "If you miss Novice Island, I can take you there free of charge.",
        "Other ports will open in time. Keep an ear on the docks.",
    ]},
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
        "again": ["Welcome back, {name}. Carry on with your training.",
                  "Come back to me once it is done."],
    },
    # "step": this NPC moves the quest on, when it is at that step; "before" is what they say without the quest
    ("novice_academy_1f", "Trainer"): {
        "art": "npcs/art/trainer.webp",
        "quest": "first_steps",
        "step": 0,
        "before": ["Hello there. If you have just arrived, speak with the Hostess at the entrance first."],
        "pages": [
            "So you are {name}. The Hostess sends every new face my way, and for good reason.",
            "I am the Trainer. From today on, I will guide you through your Novice training.",
            "You will learn to choose your targets, to move around the battlefield and to spend your strength wisely. Courage alone does not win a fight.",
            "You will practise in the Training Field, against creatures that are weak but far from harmless. Every hunt will teach you something.",
            "Listen well, train hard and do not be ashamed to fall back and rest. A living Novice can always try again.",
            "But before we begin, you will need weapons. No one goes into training empty-handed.",
            "Go and speak with the **Weapon Maintainer**, in the armory, and get your first equipment. Then we start.",
        ],
        "again": ["The **Weapon Maintainer** is waiting for you in the armory. Get your equipment, {name}."],
        "waiting": {2: ["I see you have your knife. Good. Make sure it is in your hand: we begin your training soon."]},
    },
    # "gives_weapon": reaching the end hands over the class's starting weapon (core/starter.py)
    ("novice_academy_1f", "Weapon Maintainer"): {
        "art": "npcs/art/weapon_maintainer.webp",
        "quest": "first_steps",
        "step": 1,
        "gives_weapon": True,
        "before": ["Looking for a weapon? Speak with the Hostess and the Trainer first, then come to me."],
        "pages": [
            "Hey there, {name}! The Trainer sent you, right? I can tell: you came in empty-handed.",
            "I look after every weapon and piece of equipment in the Academy. Not one leaves this room dull.",
            "Here, take this Novice Knife. It is nothing fancy, but it has started many great adventurers on their way.",
            "Treat it well. Open your **Inventory** and put it in your hand: you cannot go hunting without a weapon.",
            "And you should not fight unprotected either. Take a Freshman Hat, a Cotton Shirt, a pair of Sandals and a Hood. Equip them as well.",
            "Now go back to the **Trainer**. He will be waiting to begin your training.",
        ],
        "again": ["Keep that blade close, {name}. The **Trainer** is the one to see now."],
    },
}


def quest_marks(map_id: str, started: dict) -> dict[str, str]:
    """The quest icon beside the NPCs of a map: "offer" for one with a quest to give, "active" for those of a quest in
    progress (who gave it and who its current step sends the player to)"""
    started = started or {}
    marks = {}
    for quest_id, value in started.items():
        if quest_id in QUESTS:
            target_map, target = current_step(quest_id, value)["target"]
            if target_map == map_id:
                marks[target] = "active"
    for (dialogue_map, npc), dialogue in DIALOGUES.items():
        if dialogue_map == map_id and dialogue["quest"] and "step" not in dialogue:   # the NPCs that give quests
            marks[npc] = "active" if dialogue["quest"] in started else "offer"
    return marks


def dialogue_for(map_id: str, npc: str, name: str, started: dict) -> dict | None:
    """The pages this character would hear now, and the quest that reaching the end would start or move on"""
    dialogue = DIALOGUES.get((map_id, npc))
    if dialogue is None:
        return None
    quest, started = dialogue["quest"], started or {}
    if "step" not in dialogue:   # gives the quest
        key = "again" if quest in started else "pages"
    elif quest not in started:
        key = "before"
    else:
        step = step_of(quest, started[quest])
        key = "pages" if step == dialogue["step"] else "again"
    lines = dialogue[key]
    if key == "again" and "step" in dialogue:   # some steps have their own words
        lines = dialogue.get("waiting", {}).get(step_of(quest, started[quest]), lines)
    return {"npc": npc, "art": dialogue["art"], "pages": [page.replace("{name}", name) for page in lines],
            "quest": quest if key == "pages" else None}
