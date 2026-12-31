"""What the NPCs say (docs/quests.md): short pages the player turns. DIALOGUES, by (map id, NPC name), holds the NPC's
art and either its only lines (`pages`) or, for those with quests, what it says when it has no quest business (`idle`:
the first entry whose condition holds). SCRIPT holds the lines of the quests (core/quests.py). "{name}" is the
character's name."""

from core.quests import (ACADEMY, FIELD, QUESTS, active, is_done, is_ready, offerable, step_of)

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
    ("novice_academy_1f", "Hostess"): {"art": "npcs/art/hostess.webp", "idle": [
        (lambda log: is_done(log, "graduation"),
         ["Look at you, {name}. You are no longer a Novice of our halls in anything but name.",
          "Wherever your road leads, the Academy is proud of you."]),
        (lambda log: True, ["Welcome back, {name}. Carry on with your training.", "Come back to me once it is done."]),
    ]},
    ("novice_academy_1f", "Trainer"): {"art": "npcs/art/trainer.webp", "idle": [
        (lambda log: "first_steps" not in log,
         ["Hello there. If you have just arrived, speak with the Hostess at the entrance first."]),
        (lambda log: _at(log, "first_steps", 1),
         ["The **Weapon Maintainer** is waiting for you in the armory. Get your equipment, {name}."]),
        (lambda log: _at(log, "first_steps", 3),
         ["Go through the portal up north, {name}. I will be waiting for you in the **Training Field**."]),
        (lambda log: True, ["Practice is out in the **Training Field**, {name}. Keep at it."]),
    ]},
    ("training_field", "Trainer"): {"art": "npcs/art/trainer.webp", "idle": [
        (lambda log: not is_done(log, "first_steps"),
         ["The field can wait. Finish your first steps in the Academy, then come to me."]),
        (lambda log: "trade" in log and not is_done(log, "trade"),
         ["Sell what you gather to the **Academy Vendor**, in the cafeteria, until you make 500z."]),
        (lambda log: is_done(log, "trade"),
         ["I have taught you what I can, {name}. Go and see the **Hostess**."]),
        (lambda log: True, ["Keep your blade ready, {name}."]),
    ]},
    # "idle" covers who has no quest yet, or has already had the equipment
    ("novice_academy_1f", "Weapon Maintainer"): {"art": "npcs/art/weapon_maintainer.webp", "idle": [
        (lambda log: "first_steps" not in log or _at(log, "first_steps", 0),
         ["Looking for a weapon? Speak with the Hostess and the Trainer first, then come to me."]),
        (lambda log: True, ["Keep that blade close, {name}. It will serve you well."]),
    ]},
}

# by (quest, "offer") the pages that give it ("offer_ready" when its goals are met already); by (quest, step) the pages
# that end the step ("ready") and those said while its goals are not met ("waiting")
SCRIPT = {
    ("first_steps", "offer"): [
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
    ("first_steps", 0): {"ready": [
        "So you are {name}. The Hostess sends every new face my way, and for good reason.",
        "I am the Trainer. From today on, I will guide you through your Novice training.",
        "You will learn to choose your targets, to move around the battlefield and to spend your strength wisely. Courage alone does not win a fight.",
        "You will practise in the Training Field, against creatures that are weak but far from harmless. Every hunt will teach you something.",
        "Listen well, train hard and do not be ashamed to fall back and rest. A living Novice can always try again.",
        "But before we begin, you will need weapons. No one goes into training empty-handed.",
        "Go and speak with the **Weapon Maintainer**, in the armory, and get your first equipment. Then we start.",
    ]},
    ("first_steps", 1): {"ready": [
        "Hey there, {name}! The Trainer sent you, right? I can tell: you came in empty-handed.",
        "I look after every weapon and piece of equipment in the Academy. Not one leaves this room dull.",
        "Here, take this Novice Knife. It is nothing fancy, but it has started many great adventurers on their way.",
        "Treat it well. Open your **Inventory** and put it in your hand: you cannot go hunting without a weapon.",
        "And you should not fight unprotected either. Take a Freshman Hat, a Cotton Shirt, a pair of Sandals and a Hood. Equip them as well.",
        "Now go back to the **Trainer**. He will be waiting to begin your training.",
    ]},
    ("first_steps", 2): {"ready": [
        "Now you look like someone who can hold their own. Make sure the knife is in your hand.",
        "Words will only take you so far. The rest is learned in combat.",
        "Go through the portal up north to the **Training Field**. I will be waiting for you there.",
    ]},
    ("first_steps", 3): {"ready": [
        "There you are, {name}. This is the **Training Field**, where every Novice learns to fight.",
        "Monsters wander here in groups. Choose one and press **Hunt** to start the combat.",
        "Each turn you walk with your Move Points and attack with your Action Points, then end your turn. Strike from the side or from behind to hit harder.",
        "Watch your HP. If it runs low, leave the fight or sit down and rest.",
        "Your first steps are done. When you are ready for your first real task, speak with me again.",
    ]},
    ("hunting", "offer"): [
        "Time to put the lesson to work, {name}.",
        "First, hunt 10 **Porings** and bring me 5 **Jellopies**. They are all around you.",
        "What you gather for a task you hand over to me. Come back when you have it.",
    ],
    ("hunting", 0): {
        "ready": [
            "Ten Porings and five Jellopies. Well done! I will take those.",
            "Now for something a little tougher: hunt 5 **Fabres**, here in the field.",
        ],
        "waiting": ["10 **Porings** and 5 **Jellopies**, {name}. Come back when you have them."],
    },
    ("hunting", 1): {
        "ready": [
            "Good work with the Fabres. You are learning to pick your fights.",
            "Next, hunt 10 **Wilows** and bring me 5 **Trunks**. You will find them in the Training Field 2, further on.",
        ],
        "waiting": ["The **Fabres** are waiting, {name}. 5 of them."],
    },
    ("hunting", 2): {
        "ready": [
            "Five fine Trunks. The carpenters of the Academy will thank you.",
            "One last hunt: defeat 5 **Pickies**, also in the Training Field 2.",
        ],
        "waiting": ["10 **Wilows** and 5 **Trunks**, {name}. Look for them in the Training Field 2."],
    },
    ("hunting", 3): {
        "ready": [
            "Five Pickies! You have come a long way since you walked into the Academy.",
            "There is more to an adventurer's life than fighting. Speak with me again when you are ready.",
        ],
        "waiting": ["5 **Pickies** in the Training Field 2, {name}. You can do it."],
    },
    ("trade", "offer"): [
        "An adventurer lives from what they hunt. Those odds and ends in your bag are worth zeny.",
        "Look for the **Academy Vendor**, in the cafeteria of the Novice Academy 1F. He buys whatever you bring.",
        "Hunt, gather and sell until your sales reach 500z. The zeny stays with you.",
        "When you are done, go and see the **Hostess**.",
    ],
    ("graduation", "offer"): [
        "Let me see... first steps, hunting and trading. You have completed every lesson, {name}!",
        "There is only one thing left before your training can be concluded: reach **level 10**.",
        "Come back to me when you get there.",
    ],
    ("graduation", "offer_ready"): [
        "Let me see... first steps, hunting and trading. You have completed every lesson, {name}!",
        "And you are already level 10 or higher. There is nothing left to hold you here.",
        "Congratulations: your training at the Novice Academy is concluded!",
    ],
    ("graduation", 0): {
        "ready": [
            "Level 10! I knew you would make it, {name}.",
            "Congratulations: your training at the Novice Academy is concluded!",
        ],
        "waiting": ["Reach **level 10** and come back to me, {name}. Then your training is concluded."],
    },
}


def _at(log: dict, quest_id: str, step: int) -> bool:
    return quest_id in log and not is_done(log, quest_id) and step_of(quest_id, log[quest_id]) == step


def quest_marks(map_id: str, started: dict) -> dict[str, str]:
    """The quest icon beside the NPCs of a map: "offer" for one with a quest to give, "active" for those of a quest in
    progress (who gave it and who ends its current step)"""
    started = started or {}
    marks = {}
    for quest_id, _, step in active(started):
        for place, npc in (step["target"], QUESTS[quest_id]["offer_at"]):
            if place == map_id:
                marks[npc] = "active"
    for quest_id, quest in QUESTS.items():
        place, npc = quest["offer_at"]
        if place == map_id and offerable(quest_id, started):
            marks[npc] = "offer"
    return marks


def dialogue_for(map_id: str, npc: str, name: str, started: dict, level: int, bag) -> dict | None:
    """The pages this character would hear now; `action` is what reaching the end does to `quest`: "accept" starts it,
    "advance" ends its current step"""
    dialogue = DIALOGUES.get((map_id, npc))
    if dialogue is None:
        return None
    started, here = started or {}, (map_id, npc)

    def says(lines, quest=None, action=None):
        return {"npc": npc, "art": dialogue["art"], "pages": [line.replace("{name}", name) for line in lines],
                "quest": quest, "action": action}

    if "pages" in dialogue:
        return says(dialogue["pages"])
    mine = [(quest_id, value, step) for quest_id, value, step in active(started) if step["target"] == here]
    for quest_id, value, step in mine:
        if is_ready(step, value, level, bag):
            return says(SCRIPT[(quest_id, step_of(quest_id, value))]["ready"], quest_id, "advance")
    for quest_id, quest in QUESTS.items():
        if quest["offer_at"] == here and offerable(quest_id, started):
            ready = (quest_id, "offer_ready") in SCRIPT and is_ready(quest["steps"][0], {}, level, bag)
            return says(SCRIPT[(quest_id, "offer_ready" if ready else "offer")], quest_id, "accept")
    for quest_id, value, _ in mine:
        return says(SCRIPT[(quest_id, step_of(quest_id, value))]["waiting"])
    return says(next(lines for holds, lines in dialogue["idle"] if holds(started)))
