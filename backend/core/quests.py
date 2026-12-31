"""The quests (docs/quests.md). A character's are kept in `characters.quests`: quest id -> {"map": where it was
received, "pinned": shown on the map screen, "step": how far it went, "kills": monsters hunted in this step, "sold":
zeny made from sales in this step, "done": finished}. An NPC's dialogue (core/dialogues.py) offers a quest once the one
it `requires` is done, and ends a step when its goals are met: monsters hunted, items in the bag (handed over to the
NPC) or a level. A `sell` step ends by itself at the vendor."""
from collections import Counter

ACADEMY, FIELD = "novice_academy_1f", "training_field"
ACADEMY_NAME, FIELD_NAME = "Novice Academy 1F", "Training Field"

# "target" is who ends the step, as (map id, NPC name); "where" the map's name and "objective" what the screens read.
# Goals: "kills" {monster: how many}, "items" {item id: (name, how many)}, "sell" zeny, "level". "gives": the NPC hands
# over the starting weapon and equipment
QUESTS = {
    "first_steps": {
        "title": "First Steps", "giver": "Hostess", "map": ACADEMY_NAME, "offer_at": (ACADEMY, "Hostess"),
        "requires": None, "exp": 30,
        "steps": [
            {"target": (ACADEMY, "Trainer"), "where": ACADEMY_NAME, "objective": "Find the Trainer.",
             "description": "The Hostess welcomed you to the Novice Academy and showed you around. Speak with the "
                            "Trainer, at the Pulpit of the Novice Academy 1F, and learn how to fight and hunt."},
            {"target": (ACADEMY, "Weapon Maintainer"), "where": ACADEMY_NAME, "gives": True,
             "objective": "Speak with the Weapon Maintainer.",
             "description": "The Trainer will guide your training, but first you need weapons. Speak with the Weapon "
                            "Maintainer, in the armory of the Novice Academy 1F, to receive your first equipment."},
            {"target": (ACADEMY, "Trainer"), "where": ACADEMY_NAME, "objective": "Return to the Trainer.",
             "description": "The Weapon Maintainer gave you the Novice Knife and your first equipment. Return to the "
                            "Trainer, at the Pulpit of the Novice Academy 1F."},
            {"target": (FIELD, "Trainer"), "where": FIELD_NAME, "objective": "Meet the Trainer in the Training Field.",
             "description": "The Trainer is waiting for you in the Training Field. Go through the portal north of the "
                            "Novice Academy 1F and speak with him to begin the combat lessons."},
        ],
    },
    "hunting": {
        "title": "Hunting and Gathering", "giver": "Trainer", "map": FIELD_NAME, "offer_at": (FIELD, "Trainer"),
        "requires": "first_steps",
        "steps": [
            {"target": (FIELD, "Trainer"), "where": FIELD_NAME, "kills": {"Poring": 10},
             "items": {"jellopy": ("Jellopy", 5)}, "objective": "Hunt 10 Porings and gather 5 Jellopies.",
             "description": "Porings live in the Training Field. Hunt them, gather what they leave behind and take "
                            "the Jellopies to the Trainer."},
            {"target": (FIELD, "Trainer"), "where": FIELD_NAME, "kills": {"Fabre": 5}, "objective": "Hunt 5 Fabres.",
             "description": "The next lesson is against the Fabres of the Training Field. Report to the Trainer when "
                            "you are done."},
            {"target": (FIELD, "Trainer"), "where": FIELD_NAME, "kills": {"Wilow": 10},
             "items": {"trunk": ("Trunk", 5)}, "objective": "Hunt 10 Wilows and gather 5 Trunks.",
             "description": "Wilows stand in the Training Field 2, past the first field. Hunt them and take the Trunks "
                            "to the Trainer."},
            {"target": (FIELD, "Trainer"), "where": FIELD_NAME, "kills": {"Picky": 5}, "objective": "Hunt 5 Pickies.",
             "description": "Your last hunting lesson: the Pickies of the Training Field 2. Report to the Trainer when "
                            "you are done."},
        ],
    },
    "trade": {
        "title": "Buying and Selling", "giver": "Trainer", "map": FIELD_NAME, "offer_at": (FIELD, "Trainer"),
        "requires": "hunting",
        "steps": [
            {"target": (ACADEMY, "Academy Vendor"), "where": ACADEMY_NAME, "sell": 500,
             "objective": "Sell what you hunt until you make 500z.",
             "description": "Hunt and gather items, then sell them to the Academy Vendor, in the cafeteria of the "
                            "Novice Academy 1F, until your sales reach 500z. The zeny is yours to keep. When you are "
                            "done, go and see the Hostess."},
        ],
    },
    "graduation": {
        "title": "Graduation", "giver": "Hostess", "map": ACADEMY_NAME, "offer_at": (ACADEMY, "Hostess"),
        "requires": "trade",
        "steps": [
            {"target": (ACADEMY, "Hostess"), "where": ACADEMY_NAME, "level": 10,
             "objective": "Reach level 10 and speak with the Hostess.",
             "description": "All your lessons are done. Reach level 10 and speak with the Hostess, at the entrance of "
                            "the Novice Academy 1F, to conclude your training."},
        ],
    },
}


def entry_of(value) -> dict:
    """A quest saved by the first version is just its status, a text"""
    return value if isinstance(value, dict) else {}


def is_done(started: dict, quest_id: str) -> bool:
    return bool(entry_of((started or {}).get(quest_id)).get("done"))


def active(started: dict):
    """(quest id, entry, current step) of every quest in progress"""
    for quest_id, value in (started or {}).items():
        if quest_id in QUESTS and not is_done(started, quest_id):
            yield quest_id, entry_of(value), current_step(quest_id, value)


def offerable(quest_id: str, started: dict) -> bool:
    required = QUESTS[quest_id]["requires"]
    return quest_id not in (started or {}) and (required is None or is_done(started, required))


def new_entry(map_name: str) -> dict:
    return {"map": map_name, "pinned": True, "step": 0}   # a new quest is shown on the map at once


def step_of(quest_id: str, value) -> int:
    return min(entry_of(value).get("step", 0), len(QUESTS[quest_id]["steps"]) - 1)


def current_step(quest_id: str, value) -> dict:
    return QUESTS[quest_id]["steps"][step_of(quest_id, value)]


def bag_counts(carried) -> Counter:
    """Units of each item in the bag (what an NPC can be given)"""
    counts = Counter()
    for entry in carried:
        if entry.slot.startswith("bag_"):
            counts[entry.item_id] += entry.amount
    return counts


def goals(step: dict, value, level: int, bag: Counter) -> list[dict]:
    entry = entry_of(value)
    found = [{"label": f"{monster} hunted", "have": entry.get("kills", {}).get(monster, 0), "need": need}
             for monster, need in step.get("kills", {}).items()]
    found += [{"label": f"{name} in the bag", "have": bag.get(item_id, 0), "need": need}
              for item_id, (name, need) in step.get("items", {}).items()]
    if "sell" in step:
        found.append({"label": "Zeny from sales", "have": entry.get("sold", 0), "need": step["sell"]})
    if "level" in step:
        found.append({"label": "Level", "have": level, "need": step["level"]})
    return [{**goal, "have": min(goal["have"], goal["need"])} for goal in found]


def is_ready(step: dict, value, level: int, bag: Counter) -> bool:
    return all(goal["have"] >= goal["need"] for goal in goals(step, value, level, bag))


def advance(quest_id: str, value) -> dict:
    """The entry after its current step: the next one, or done"""
    entry = {key: each for key, each in entry_of(value).items() if key not in ("kills", "sold")}
    step = step_of(quest_id, value) + 1
    if step >= len(QUESTS[quest_id]["steps"]):
        return {**entry, "done": True, "pinned": False}
    return {**entry, "step": step}


def record_kills(started: dict, kills: list[str]) -> dict:
    """The quests after a won hunt: the monsters the current step asks for are counted"""
    result, counts = dict(started or {}), Counter(kills)
    for quest_id, entry, step in active(started):
        wanted = step.get("kills", {})
        if any(counts[monster] for monster in wanted):
            done = entry.get("kills", {})
            result[quest_id] = {**entry, "kills": {monster: min(need, done.get(monster, 0) + counts[monster])
                                                   for monster, need in wanted.items()}}
    return result


def record_sale(started: dict, total: int) -> tuple[dict, str | None]:
    """The quests after a sale, and the title of the one it finished"""
    result, finished = dict(started or {}), None
    for quest_id, entry, step in active(started):
        if "sell" in step:
            sold = entry.get("sold", 0) + total
            if sold >= step["sell"]:
                result[quest_id], finished = advance(quest_id, entry), QUESTS[quest_id]["title"]
            else:
                result[quest_id] = {**entry, "sold": sold}
    return result, finished


def quest_log(started: dict, level: int, bag: Counter) -> list[dict]:
    """A character's quests as the screens list them, finished ones included"""
    log = []
    for quest_id, value in (started or {}).items():
        if quest_id not in QUESTS:
            continue
        quest, step, done = QUESTS[quest_id], current_step(quest_id, value), is_done(started, quest_id)
        log.append({"id": quest_id, "title": quest["title"], "giver": quest["giver"],
                    "status": "completed" if done else "active",
                    "objective": "Completed." if done else step["objective"], "where": step["where"],
                    "step": step_of(quest_id, value) + 1, "steps": len(quest["steps"]),
                    "description": step["description"], "map": entry_of(value).get("map") or quest["map"],
                    "goals": [] if done else goals(step, value, level, bag),
                    "ready": not done and is_ready(step, value, level, bag),
                    "pinned": not done and bool(entry_of(value).get("pinned"))})
    return log
