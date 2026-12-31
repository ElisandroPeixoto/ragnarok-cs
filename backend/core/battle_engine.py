"""Server-side battle engine (docs/sistema-de-combate.md).

The whole battle runs here: positions, turns, AP, movement, attacks, the monsters' AI and the end of the hunt. The
client only draws the state and plays back the `events` each action returns (a walk, a hit...), so it can animate
them. Pure Python, no database: the endpoint (api/v1/endpoints/battles.py) builds the units and settles the result.
"""
import copy
import random
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from core import attributes as rules
from core import skills as skill_rules

# ---------- rules ----------
TURN_DURATION = 30          # seconds the hero has to play
TURN_GRACE = 1.5            # seconds of tolerance for a client's timeout call (network delay)
WALK_SECONDS_PER_TILE = 0.35   # how long a tile takes to walk on the client: used to budget the turn clock
ENEMY_ACTION_SECONDS = 0.7     # pause the client leaves between the monsters' actions

BOARD = {
    "background_image": "battle_boards/training_clearing.jpg",
    "width": 1100, "height": 700,
    "columns": 10, "rows": 10,
    "tile_width": 96, "tile_height": 48,
    "origin_x": 580, "origin_y": 140,    # pixel centre of tile (0, 0)
    "blocked_tiles": [],
}
COLUMNS, ROWS = BOARD["columns"], BOARD["rows"]
BLOCKED = {tuple(tile) for tile in BOARD["blocked_tiles"]}

SPAWN_COLUMNS = {"player": (0,), "enemy": (7, 8, 9)}
SPAWN_FACING = {"player": "se", "enemy": "nw"}
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))   # walk only along rows/columns (no diagonals)
AROUND = (*NEIGHBOURS, (1, 1), (1, -1), (-1, 1), (-1, -1))   # what an area skill hits

# the tile step each facing looks towards
FACING_STEPS = {"se": (1, 0), "nw": (-1, 0), "sw": (0, 1), "ne": (0, -1)}
# percent added to a blow or spell that does not come from the front of its target
ANGLE_BONUS = {"side": 10, "back": 25}

# battles are kept in memory (one backend process); an abandoned one is dropped after this long
BATTLE_TTL = 2 * 60 * 60
MAX_BATTLES = 500


# ---------- geometry ----------
def inside(col: int, row: int) -> bool:
    return 0 <= col < COLUMNS and 0 <= row < ROWS


def manhattan(col1: int, row1: int, col2: int, row2: int) -> int:
    return abs(col1 - col2) + abs(row1 - row2)


def in_range(col: int, row: int, target_col: int, target_row: int, skill_range: int) -> bool:
    """Target aligned on the same col or row"""
    delta_col, delta_row = abs(col - target_col), abs(row - target_row)
    if delta_col != 0 and delta_row != 0:
        return False
    return 1 <= delta_col + delta_row <= skill_range


def facing_for(delta_col: int, delta_row: int) -> str | None:
    """Sprite facing for a displacement. +col=SE, -col=NW, +row=SW, -row=NE."""
    if delta_col == 0 and delta_row == 0:
        return None
    if abs(delta_col) >= abs(delta_row):
        return "se" if delta_col > 0 else "nw"
    return "sw" if delta_row > 0 else "ne"


def attack_angle(attacker: dict, target: dict) -> str:
    """Where the attacker stands as the target sees it: "front", "side" or "back". The exact diagonals count as front
    or back, whichever they lean to."""
    step_col, step_row = FACING_STEPS[target["facing"]]
    delta_col, delta_row = attacker["col"] - target["col"], attacker["row"] - target["row"]
    along = delta_col * step_col + delta_row * step_row
    across = abs(delta_col * step_row - delta_row * step_col)
    if across > abs(along):
        return "side"
    return "back" if along < 0 else "front"


class BattleError(Exception):
    """A refused action (the endpoint turns it into a 4xx)."""
    def __init__(self, reason: str, status: int = 422):
        self.reason, self.status = reason, status
        super().__init__(reason)


@dataclass
class Battle:
    character_id: int
    map_id: str
    units: dict
    skills: dict
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created: float = field(default_factory=time.monotonic)
    turn_order: list = field(default_factory=list)
    turn_index: int = 0
    round: int = 1
    winner: str | None = None
    turn_deadline: float = 0.0
    log: list = field(default_factory=list)
    kills: list = field(default_factory=list)            # names of the monsters the hero killed
    damage_taken: int = 0                                 # damage the hero received
    monster_names: dict = field(default_factory=dict)
    monster_damage: dict = field(default_factory=dict)    # damage the hero dealt to each monster
    settled: bool = False
    spot_id: str = ""                    # the map's group of monsters being hunted (core/spots.py)
    background_image: str | None = None                   # the map's picture, faded behind the battle screen
    events: list = field(default_factory=list)            # events of the action being processed
    stolen: list = field(default_factory=list)            # (character id, item id) taken with Steal, handed over at the end
    walls: list = field(default_factory=list)             # Fire Wall tiles: {"col", "row", "until", "damage", "caster"}
    members: set = field(default_factory=set)             # the ids of the characters fighting

    # ----- getters -----
    @property
    def current_unit_id(self) -> str:
        return self.turn_order[self.turn_index]

    def current_unit(self) -> dict:
        return self.units[self.current_unit_id]

    def unit_at(self, col: int, row: int) -> str | None:
        """Id of the LIVING unit on that tile (or None)."""
        for unit_id, unit in self.units.items():
            if unit["hp"] > 0 and unit["col"] == col and unit["row"] == row:
                return unit_id
        return None

    def heroes(self) -> list[dict]:
        return [unit for unit in self.units.values() if unit["team"] == "player"]

    def hero_turn(self) -> bool:
        return self.winner is None and self.current_unit()["team"] == "player"

    # ----- log -----
    def add_log(self, kind: str, **fields) -> dict:
        entry = {"round": self.round, "kind": kind, **fields}
        self.log.append(entry)
        return entry


# ---------- creation ----------
def _place_unit(unit: dict, taken: set) -> bool:
    """Picks the unit's starting tile at random among the free ones of its team's columns."""
    free = [(col, row) for col in SPAWN_COLUMNS[unit["team"]] for row in range(ROWS) if (col, row) not in taken]
    if not free:
        return False
    unit["col"], unit["row"] = random.choice(free)
    taken.add((unit["col"], unit["row"]))
    unit["facing"] = SPAWN_FACING[unit["team"]]
    return True


def new_battle(character_id: int, map_id: str, heroes: list[dict], skills: dict, monsters: list[dict]) -> Battle:
    """The party (the character in use first) plus the hunt's monsters (already rolled), each on a random free tile of
    its side. The heroes play first, one at a time: `hero` is the leader, `hero_2`... the companions."""
    units = {}
    battle = Battle(character_id=character_id, map_id=map_id, units=units, skills=skills)
    taken = set(BLOCKED)
    for number, hero in enumerate(heroes, start=1):
        unit_id = "hero" if number == 1 else f"hero_{number}"
        units[unit_id] = copy.deepcopy(hero)
        units[unit_id].update(ap=0, bonus_ap=0, ap_cap=units[unit_id]["max_ap"] + rules.AP_CARRY,
                              mp=units[unit_id]["max_mp"], hp_start=units[unit_id]["hp"])
        _place_unit(units[unit_id], taken)
        battle.turn_order.append(unit_id)
        battle.members.add(units[unit_id].get("character_id", character_id))
    for number, monster in enumerate(monsters, start=1):
        unit = copy.deepcopy(monster)
        unit["mp"] = unit["max_mp"]
        if not _place_unit(unit, taken):
            break   # the enemy columns are full
        unit_id = f"monster_{number}"
        units[unit_id] = unit
        battle.turn_order.append(unit_id)
        battle.monster_names[unit_id] = unit["name"]
        battle.monster_damage[unit_id] = 0
    _refill_ap(units["hero"])   # the others are filled when their first turn comes
    battle.turn_deadline = time.monotonic() + TURN_DURATION
    return battle


def discard_for(character_id: int) -> None:
    """Drops the character's unfinished hunts, so that an old one can no longer touch their HP"""
    for battle_id, battle in list(BATTLES.items()):
        if battle.winner is None and (battle.character_id == character_id or character_id in battle.members):
            del BATTLES[battle_id]


def _refill_ap(unit: dict) -> None:
    """AP and MP at the start of a turn. MP (walking) starts over every turn. ASPD charges a fraction of an extra AP
    every turn (in 1/ASPD_PER_AP of an AP, whole numbers). The hero keeps up to AP_CARRY unspent AP, with ASPD's AP
    apart in `bonus_ap`; a monster starts every turn over."""
    unit["mp"] = unit["max_mp"] + (1 if has_effect(unit, "Increase AGI") else 0)
    extra, unit["ap_charge"] = divmod(unit.get("ap_charge", 0) + unit.get("aspd", 0), rules.ASPD_PER_AP)
    if unit["team"] != "player":
        unit["ap"] = unit["max_ap"] + extra
        return
    unit["ap_cap"] = unit["max_ap"] + rules.AP_CARRY
    unit["ap"] = min(unit["ap_cap"], unit["ap"] + unit["max_ap"])
    unit["bonus_ap"] = min(unit["ap_cap"] - unit["ap"], unit["bonus_ap"] + extra)


def usable_ap(unit: dict, skill_name: str) -> int:
    """The AP the unit has for this skill"""
    bonus = unit.get("bonus_ap", 0) if skill_name in skill_rules.BONUS_AP_SKILLS else 0
    return unit["ap"] + bonus


def spend_ap(unit: dict, cost: int, skill_name: str) -> None:
    """ASPD's AP goes first where it may be used: it is the one that pays for less"""
    if usable_ap(unit, skill_name) > unit["ap"]:
        from_bonus = min(unit["bonus_ap"], cost)
        unit["bonus_ap"] -= from_bonus
        cost -= from_bonus
    unit["ap"] -= cost


# ---------- movement ----------
def find_path(battle: Battle, unit_id: str, col: int, row: int) -> list[tuple[int, int]] | None:
    """Shortest path (BFS) to the tile, avoiding obstacles and living units.
    List of tiles without the starting one (len = MP cost); None if there is no path."""
    unit = battle.units[unit_id]
    start, goal = (unit["col"], unit["row"]), (col, row)
    blocked = set(BLOCKED)
    blocked.update((other["col"], other["row"]) for other_id, other in battle.units.items()
                   if other_id != unit_id and other["hp"] > 0)

    came_from = {start: None}
    queue = deque([start])
    while queue and goal not in came_from:
        current = queue.popleft()
        for delta_col, delta_row in NEIGHBOURS:
            neighbour = (current[0] + delta_col, current[1] + delta_row)
            if neighbour in came_from or neighbour in blocked or not inside(*neighbour):
                continue
            came_from[neighbour] = current
            queue.append(neighbour)

    if goal not in came_from:
        return None
    path = []
    while goal != start:
        path.append(goal)
        goal = came_from[goal]
    return path[::-1]


def reachable_tiles(battle: Battle, unit_id: str) -> dict[tuple[int, int], list[tuple[int, int]]]:
    """Every tile the unit can walk to with the MP it has left -> the path (one BFS for the whole board)."""
    unit = battle.units[unit_id]
    start = (unit["col"], unit["row"])
    blocked = set(BLOCKED)
    blocked.update((other["col"], other["row"]) for other_id, other in battle.units.items()
                   if other_id != unit_id and other["hp"] > 0)
    came_from = {start: None}
    depth = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if depth[current] >= unit["mp"]:
            continue
        for delta_col, delta_row in NEIGHBOURS:
            neighbour = (current[0] + delta_col, current[1] + delta_row)
            if neighbour in came_from or neighbour in blocked or not inside(*neighbour):
                continue
            came_from[neighbour] = current
            depth[neighbour] = depth[current] + 1
            queue.append(neighbour)
    paths = {}
    for tile in came_from:
        if tile == start:
            continue
        path, step = [], tile
        while step != start:
            path.append(step)
            step = came_from[step]
        paths[tile] = path[::-1]
    return paths


def can_move(battle: Battle, unit_id: str, col: int, row: int) -> tuple[bool, str, int]:
    """(ok, reason, MP cost). Cost = 1 MP by tile of the shortest path"""
    if battle.winner:
        return False, "battle is over", 0
    if battle.current_unit_id != unit_id:
        return False, "not this unit's turn", 0
    unit = battle.units[unit_id]
    if (col, row) == (unit["col"], unit["row"]):
        return False, "already on this tile", 0
    if not inside(col, row):
        return False, "outside the board", 0
    if (col, row) in BLOCKED:
        return False, "tile is blocked", 0
    occupant = battle.unit_at(col, row)
    if occupant is not None and occupant != unit_id:
        return False, "tile is occupied", 0
    path = find_path(battle, unit_id, col, row)
    if path is None:
        return False, "no path to this tile", 0
    if len(path) > unit["mp"]:
        return False, "not enough MP", len(path)
    return True, "", len(path)


def perform_move(battle: Battle, unit_id: str, col: int, row: int) -> dict:
    ok, reason, cost = can_move(battle, unit_id, col, row)
    if not ok:
        return {"ok": False, "reason": reason}
    unit = battle.units[unit_id]
    path = find_path(battle, unit_id, col, row)
    wall = None
    if unit["team"] == "enemy":   # a Fire Wall stops whoever walks into it
        for step, tile in enumerate(path):
            wall = next((each for each in battle.walls if (each["col"], each["row"]) == tile), None)
            if wall:
                path, cost = path[:step + 1], step + 1
                break
    walked = [(unit["col"], unit["row"]), *path]
    (prev_col, prev_row), (new_col, new_row) = walked[-2:]
    unit["col"], unit["row"] = new_col, new_row
    unit["facing"] = facing_for(new_col - prev_col, new_row - prev_row)
    unit["mp"] -= cost
    unit.get("effects", {}).pop("Safety Wall", None)   # it stays on the tile left behind
    unit.get("effects", {}).pop("Hiding", None)        # moving gives the place away
    entry = battle.add_log("move", actor=unit["name"], tiles=cost, dest=[new_col, new_row])
    battle.events.append({"type": "move", "unit": unit_id, "path": [list(tile) for tile in walked],
                          "facing": unit["facing"], "ap": unit["ap"], "bonus_ap": unit.get("bonus_ap", 0), "mp": unit["mp"],
                          "effects": dict(unit.get("effects", {})), "log": [entry]})
    if wall:
        _burn(battle, unit_id, wall)
    return {"ok": True, "reason": ""}


# ---------- skills ----------
def has_effect(unit: dict, name: str) -> bool:
    return name in unit.get("effects", {})


def _bonus(unit: dict, name: str) -> int:
    """The strength of an effect on the unit, set by the level of the skill that left it"""
    return unit.get("bonus", {}).get(name, skill_rules.bonus_at(name, 1))


def _raised(unit: dict, name: str) -> int:
    """What the effect adds to the unit now (0 without it)"""
    return _bonus(unit, name) if has_effect(unit, name) else 0


def skill_of(battle: Battle, unit: dict, name: str) -> dict | None:
    """The skill as this unit uses it: each hero has its own levels"""
    return unit.get("skill_data", {}).get(name) or battle.skills.get(name)


def area_targets(battle: Battle, caster_id: str) -> list[str]:
    """Living enemies on the tiles around the caster"""
    caster = battle.units[caster_id]
    return [unit_id for unit_id, unit in battle.units.items()
            if unit["team"] != caster["team"] and unit["hp"] > 0
            and (unit["col"] - caster["col"], unit["row"] - caster["row"]) in AROUND]


def roll_attack(attacker: dict, target: dict, skill: dict, angle_bonus: int = 0) -> tuple[int, bool, bool]:
    """(damage, missed, critical). A critical never misses and deals more; the defense still counts."""
    critical_chance = attacker.get("critical", 0) - target.get("luk", 0) * 0.1
    critical = random.random() * 100 < critical_chance
    hit = attacker["hit"] + _raised(attacker, "Blessing") + _raised(attacker, "Improve Concentration")
    flee = target["flee"] + _raised(target, "Increase AGI") + _raised(target, "Improve Concentration")
    if not critical and random.random() * 100 >= rules.hit_chance(hit, flee):
        return 0, True, False
    power = attacker["attack"] * skill["damage"] / 100 * (1 + _raised(attacker, "Blessing") / 100)
    power *= random.uniform(1 - rules.DAMAGE_VARIANCE, 1 + rules.DAMAGE_VARIANCE)
    if critical:
        power *= rules.CRITICAL_MULTIPLIER
    power *= 1 + angle_bonus / 100
    if has_effect(attacker, "Provoke"):
        power *= skill_rules.PROVOKE_ATTACK
    if has_effect(target, "Provoke"):
        power *= 1 + _bonus(target, "Provoke") / 100
    defense = target["defense"] + _raised(target, "Endure") + _raised(target, "Angelus")
    return rules.damage_after_defense(power, defense), False, critical


def roll_spell(attacker: dict, target: dict, percent: int, angle_bonus: int = 0) -> int:
    """A spell always lands: Magic Attack against Magic Defense"""
    power = attacker["magic_attack"] * percent / 100 * (1 + _raised(attacker, "Blessing") / 100)
    power *= random.uniform(1 - rules.DAMAGE_VARIANCE, 1 + rules.DAMAGE_VARIANCE)
    power *= 1 + angle_bonus / 100
    if has_effect(target, "Provoke"):
        power *= 1 + _bonus(target, "Provoke") / 100
    return rules.damage_after_defense(power, target["magic_defense"])


def _any_direction(skill_name: str, skill: dict) -> bool:
    """Spells, arrows and what is given to companions reach any tile within range, not only straight ahead"""
    return skill_name in skill_rules.SPELLS or skill.get("ranged", False) or skill.get("target") == "ally"


def reaches(col: int, row: int, target_col: int, target_row: int, skill_name: str, skill: dict) -> bool:
    if _any_direction(skill_name, skill):
        return 1 <= manhattan(col, row, target_col, target_row) <= skill["range"]
    return in_range(col, row, target_col, target_row, skill["range"])


def _tile(target_id: str) -> tuple[int, int] | None:
    """A ground skill's target comes as col,row."""
    try:
        col, row = (int(value) for value in target_id.split(","))
    except ValueError:
        return None
    return (col, row) if inside(col, row) and (col, row) not in BLOCKED else None


def can_attack(battle: Battle, attacker_id: str, target_id: str, skill_name: str) -> tuple[bool, str]:
    if battle.winner:
        return False, "battle is over"
    if battle.current_unit_id != attacker_id:
        return False, "not this unit's turn"
    attacker = battle.units[attacker_id]
    target = battle.units.get(target_id)
    skill = skill_of(battle, attacker, skill_name)
    if skill is None or skill_name not in attacker.get("skills", []):
        return False, "unit does not know this skill"
    kind = skill.get("target", "enemy")
    if kind == "passive":
        return False, "a passive skill cannot be used"
    if attacker["hp"] <= 0:
        return False, "unit is dead"
    if kind == "ground":
        if usable_ap(attacker, skill_name) < skill["ap_cost"]:
            return False, "not enough AP"
        tile = _tile(target_id)
        if tile is None or battle.unit_at(*tile) is not None:
            return False, "choose a free tile"
        if not reaches(attacker["col"], attacker["row"], *tile, skill_name, skill):
            return False, "target out of range"
        return True, ""
    if target is None or target["hp"] <= 0:
        return False, "invalid target"
    if kind == "enemy" and attacker["team"] == target["team"]:
        return False, "cannot attack an ally"
    if attacker["team"] == "enemy" and has_effect(target, "Hiding"):
        return False, "cannot see the target"
    if kind == "ally" and attacker["team"] != target["team"]:
        return False, "choose yourself or a companion"
    if kind not in ("enemy", "ally") and target_id != attacker_id:
        return False, "this skill is used on yourself"
    if skill_name in skill_rules.NEEDS_BOW and attacker.get("weapon") != "bow":
        return False, "a bow is needed"
    if skill_name == "Back Slide" and not _slide_path(battle, attacker_id):
        return False, "no room behind you"
    if skill_name == skill_rules.STEAL and (target.get("robbed") or not target.get("loot")):
        return False, "nothing left to steal"
    if usable_ap(attacker, skill_name) < skill["ap_cost"]:
        return False, "not enough AP"
    if kind == "area":
        return (True, "") if area_targets(battle, attacker_id) else (False, "no enemy around")
    far = kind == "enemy" or (kind == "ally" and target_id != attacker_id)
    if far and not reaches(attacker["col"], attacker["row"], target["col"], target["row"], skill_name, skill):
        return False, "target out of range"
    return True, ""


def perform_attack(battle: Battle, attacker_id: str, target_id: str, skill_name: str) -> dict:
    """Uses a skill: a hit on one enemy, a hit on every enemy around, or an effect on someone"""
    ok, reason = can_attack(battle, attacker_id, target_id, skill_name)
    if not ok:
        return {"ok": False, "reason": reason}
    attacker = battle.units[attacker_id]
    skill = skill_of(battle, attacker, skill_name)
    spend_ap(attacker, skill["ap_cost"], skill_name)
    if skill_name != "Hiding":
        attacker.get("effects", {}).pop("Hiding", None)   # acting gives the place away
    if skill_name in skill_rules.EFFECT_SKILLS:
        if skill.get("target") == "allies":
            party = [uid for uid, unit in battle.units.items()
                     if unit["team"] == attacker["team"] and unit["hp"] > 0]
            for each in party:
                _apply_effect(battle, attacker_id, each, skill_name)
        else:
            _apply_effect(battle, attacker_id, target_id, skill_name)
        return {"ok": True, "reason": ""}
    if skill_name in skill_rules.HEALING:
        _restore(battle, attacker_id, target_id, skill_name)
        return {"ok": True, "reason": ""}
    if skill_name == "Back Slide":
        _slide(battle, attacker_id)
        return {"ok": True, "reason": ""}
    if skill_name == skill_rules.STEAL:
        _steal(battle, attacker_id, target_id)
        return {"ok": True, "reason": ""}
    if skill.get("target") == "ground":
        _raise_wall(battle, attacker_id, _tile(target_id), skill_name)
        return {"ok": True, "reason": ""}
    targets = area_targets(battle, attacker_id) if skill.get("target") == "area" else [target_id]
    radius = skill_rules.SPLASH.get(skill_name, 0)
    if radius:
        center = battle.units[target_id]
        targets += [unit_id for unit_id, unit in battle.units.items()
                    if unit_id != target_id and unit["team"] != attacker["team"] and unit["hp"] > 0
                    and max(abs(unit["col"] - center["col"]), abs(unit["row"] - center["row"])) <= radius]
    for index, each in enumerate(targets):
        _strike(battle, attacker_id, each, skill_name, first=index == 0)
    for _ in range(skill_rules.STRIKES.get(skill_name, 1) - 1):
        if battle.units[target_id]["hp"] > 0:
            _strike(battle, attacker_id, target_id, skill_name, combo=True)
    if (skill_name == "Basic Attack" and attacker.get("weapon") == "dagger" and battle.units[target_id]["hp"] > 0
            and random.random() * 100 < attacker.get("double_attack", 0)):
        _strike(battle, attacker_id, target_id, skill_name, combo=True, label="Double Attack")
    _check_end(battle)
    return {"ok": True, "reason": ""}


def _face(attacker: dict, target: dict) -> None:
    facing = facing_for(target["col"] - attacker["col"], target["row"] - attacker["row"])
    if facing:
        attacker["facing"] = facing


def _apply_effect(battle: Battle, caster_id: str, target_id: str, skill_name: str) -> None:
    caster, target = battle.units[caster_id], battle.units[target_id]
    bonus = skill_of(battle, caster, skill_name).get("bonus") or skill_rules.bonus_at(skill_name, 1) or 0
    lasts = bonus if skill_name == "Hiding" else skill_rules.DURATION
    target.setdefault("effects", {})[skill_name] = battle.round + lasts   # the round it is gone
    target.setdefault("bonus", {})[skill_name] = bonus
    _face(caster, target)
    if skill_name == "Safety Wall":
        target["safety_blocks"] = bonus
    entry = battle.add_log("skill", actor=caster["name"], skill=skill_name,
                           target=None if caster_id == target_id else target["name"])
    battle.events.append({"type": "effect", "caster": caster_id, "target": target_id, "skill": skill_name,
                          "facing": caster["facing"], "ap": caster["ap"], "bonus_ap": caster.get("bonus_ap", 0), "effects": dict(target["effects"]),
                          "log": [entry]})


def _restore(battle: Battle, caster_id: str, target_id: str, skill_name: str) -> None:
    """Heal and Detoxify: HP back at once"""
    caster, target = battle.units[caster_id], battle.units[target_id]
    skill = skill_of(battle, caster, skill_name)
    power = caster["magic_attack"] * skill["damage"] / 100 * (1 + _raised(caster, "Blessing") / 100)
    amount = round(power * random.uniform(1 - rules.DAMAGE_VARIANCE, 1 + rules.DAMAGE_VARIANCE))
    if skill_name == "Heal":
        amount += 10
    if skill_name == "Detoxify":
        target.get("effects", {}).pop(skill_rules.POISON, None)
    _face(caster, target)
    _give_hp(battle, caster_id, target_id, skill_name, amount)


def _give_hp(battle: Battle, caster_id: str, target_id: str, skill_name: str, amount: int,
             ambient: bool = False) -> None:
    caster, target = battle.units[caster_id], battle.units[target_id]
    amount = max(0, min(amount, target["max_hp"] - target["hp"]))
    target["hp"] += amount
    entry = battle.add_log("heal", actor=caster["name"], skill=skill_name, target=target["name"], amount=amount)
    battle.events.append({"type": "heal", "caster": caster_id, "target": target_id, "skill": skill_name,
                          "amount": amount, "target_hp": target["hp"], "facing": caster["facing"], "ap": caster["ap"],
                          "bonus_ap": caster.get("bonus_ap", 0), "effects": dict(target.get("effects", {})),
                          "ambient": ambient, "log": [entry]})


def _slide_path(battle: Battle, unit_id: str) -> list[tuple[int, int]]:
    """The free tiles behind the unit, up to Back Slide's length"""
    unit = battle.units[unit_id]
    back_col, back_row = {"se": (-1, 0), "nw": (1, 0), "sw": (0, -1), "ne": (0, 1)}[unit["facing"]]
    path = []
    for step in range(1, skill_rules.SLIDE_TILES + 1):
        tile = (unit["col"] + back_col * step, unit["row"] + back_row * step)
        if not inside(*tile) or tile in BLOCKED or battle.unit_at(*tile) is not None:
            break
        path.append(tile)
    return path


def _slide(battle: Battle, unit_id: str) -> None:
    unit = battle.units[unit_id]
    walked = [(unit["col"], unit["row"]), *_slide_path(battle, unit_id)]
    unit["col"], unit["row"] = walked[-1]
    unit.get("effects", {}).pop("Safety Wall", None)
    entry = battle.add_log("skill", actor=unit["name"], skill="Back Slide", target=None)
    battle.events.append({"type": "move", "unit": unit_id, "path": [list(tile) for tile in walked],
                          "facing": unit["facing"], "ap": unit["ap"], "bonus_ap": unit.get("bonus_ap", 0),
                          "effects": dict(unit.get("effects", {})), "slide": True, "log": [entry]})


def _steal(battle: Battle, caster_id: str, target_id: str) -> None:
    """A chance to take one of the monster's items, picked by how often it drops it; once per monster"""
    caster, target = battle.units[caster_id], battle.units[target_id]
    chance = skill_of(battle, caster, skill_rules.STEAL).get("bonus") or skill_rules.bonus_at(skill_rules.STEAL, 1)
    loot = None
    if random.random() * 100 < chance:
        loot = random.choices(target["loot"], weights=[each["rate"] for each in target["loot"]])[0]
        target["robbed"] = True
        battle.stolen.append((caster["character_id"], loot["item_id"]))
    _face(caster, target)
    entry = battle.add_log("steal", actor=caster["name"], target=target["name"], item=loot["name"] if loot else None)
    battle.events.append({"type": "effect", "caster": caster_id, "target": target_id, "skill": skill_rules.STEAL,
                          "facing": caster["facing"], "ap": caster["ap"], "bonus_ap": caster.get("bonus_ap", 0),
                          "effects": dict(target.get("effects", {})), "log": [entry]})


def _raise_wall(battle: Battle, caster_id: str, tile: tuple[int, int], skill_name: str) -> None:
    """A Fire Wall across the line from the caster to the chosen tile"""
    caster = battle.units[caster_id]
    delta_col, delta_row = tile[0] - caster["col"], tile[1] - caster["row"]
    side = (0, 1) if abs(delta_col) >= abs(delta_row) else (1, 0)
    until = battle.round + skill_rules.DURATION
    width = range(-skill_rules.FIRE_WALL_WIDTH, skill_rules.FIRE_WALL_WIDTH + 1)
    tiles = [(tile[0] + side[0] * n, tile[1] + side[1] * n) for n in width]
    tiles = [each for each in tiles if inside(*each) and each not in BLOCKED and battle.unit_at(*each) is None]
    battle.walls = [wall for wall in battle.walls if (wall["col"], wall["row"]) not in tiles]
    battle.walls += [{"col": col, "row": row, "until": until, "damage": skill_of(battle, caster, skill_name)["damage"],
                      "caster": caster_id}
                     for col, row in tiles]
    caster["facing"] = facing_for(delta_col, delta_row) or caster["facing"]
    entry = battle.add_log("skill", actor=caster["name"], skill=skill_name, target=None)
    battle.events.append({"type": "wall", "caster": caster_id, "skill": skill_name, "facing": caster["facing"],
                          "ap": caster["ap"], "bonus_ap": caster.get("bonus_ap", 0), "walls": wall_tiles(battle), "log": [entry]})


def wall_tiles(battle: Battle) -> list[list[int]]:
    return [[wall["col"], wall["row"]] for wall in battle.walls]


def _burn(battle: Battle, target_id: str, wall: dict) -> None:
    hero, target = battle.units[wall["caster"]], battle.units[target_id]
    damage = roll_spell(hero, target, wall["damage"])
    _hurt(battle, wall["caster"], target_id, "Fire Wall", damage, False, False, ambient=True)
    _check_end(battle)


def _strike(battle: Battle, attacker_id: str, target_id: str, skill_name: str, first: bool = True,
            combo: bool = False, label: str | None = None) -> None:
    """One hit (the AP is already paid); `first` marks the chosen target of a skill that hits several, `combo` a
    further blow of the same use, and `label` the name it is shown by"""
    attacker, target = battle.units[attacker_id], battle.units[target_id]
    skill = skill_of(battle, attacker, skill_name)
    blocked = False
    angle = attack_angle(attacker, target)   # read before the blow turns the target
    angle_bonus = ANGLE_BONUS.get(angle, 0)
    if skill_name in skill_rules.SPELLS:
        damage, miss, critical = roll_spell(attacker, target, skill["damage"], angle_bonus), False, False
    elif has_effect(target, "Safety Wall"):
        damage, miss, critical, blocked = 0, True, False, True
        target["safety_blocks"] -= 1
        if target["safety_blocks"] <= 0:
            del target["effects"]["Safety Wall"]
    else:
        damage, miss, critical = roll_attack(attacker, target, skill, angle_bonus)
    if skill_name == skill_rules.FREEZE and damage < target["hp"]:
        target.setdefault("effects", {})[skill_name] = battle.round + 2   # gone when the frozen turn is skipped
    if skill_name == skill_rules.POISON and not miss and damage < target["hp"]:
        target.setdefault("effects", {})[skill_name] = battle.round + skill_rules.DURATION + 1
        share = skill.get("bonus") or skill_rules.bonus_at(skill_name, 1)
        target.setdefault("bonus", {})[skill_name] = max(1, attacker["attack"] * share // 100)
        target["poisoned_by"] = attacker_id
    _hurt(battle, attacker_id, target_id, label or skill_name, damage, miss, critical, blocked=blocked, first=first,
          combo=combo, angle=None if miss or angle == "front" else angle)


def _hurt(battle: Battle, attacker_id: str, target_id: str, skill_name: str, damage: int, miss: bool,
          critical: bool, blocked: bool = False, first: bool = True, ambient: bool = False,
          combo: bool = False, angle: str | None = None) -> None:
    """Takes the HP and tells the client; `ambient` damage (a wall) is not an action of the attacker. A target left
    alive turns to face whoever attacked it; `angle` ("side", "back") is where a blow that landed came from."""
    attacker, target = battle.units[attacker_id], battle.units[target_id]
    if attacker["team"] == "player" and target["team"] == "enemy" and not ambient:
        _alert_species(battle, target_id)
    dealt = min(damage, target["hp"])   # an overkill counts only the HP that was left
    target["hp"] -= dealt
    if attacker["team"] == "player" and target["team"] == "enemy":
        battle.monster_damage[target_id] += dealt
    elif target["team"] == "player":
        battle.damage_taken += dealt

    if not ambient:
        _face(attacker, target)
    dead = target["hp"] == 0
    if not dead:
        if not ambient:
            _face(target, attacker)
        if target["team"] == "enemy":
            target["attacked_by"] = attacker_id   # the "move_and_attack" mode hits back at whoever hit it last

    entries = [battle.add_log("attack", actor=attacker["name"], target=target["name"], skill=skill_name,
                              damage=damage, miss=miss, critical=critical, blocked=blocked,
                              angle=angle)]
    if dead:
        entries.append(battle.add_log("defeat", target=target["name"]))
        if attacker["team"] == "player" and target["team"] == "enemy":
            battle.kills.append(target["name"])
            if len(battle.heroes()) == 1:   # a party splits the EXP: the result shows each one's share
                entries.append(battle.add_log("exp", actor=attacker["name"], exp=target.get("exp_reward", 0)))
    battle.events.append({
        "type": "attack", "attacker": attacker_id, "target": target_id, "skill": skill_name,
        "damage": damage, "miss": miss, "critical": critical, "from_player": attacker["team"] == "player", "dead": dead,
        "attacker_facing": attacker["facing"], "target_facing": target["facing"],
        "attacker_ap": attacker["ap"], "attacker_bonus_ap": attacker.get("bonus_ap", 0), "target_hp": target["hp"], "log": entries,
        "blocked": blocked, "first": first, "ambient": ambient, "angle": angle, "spell": skill_name in skill_rules.SPELLS,
        "splash": skill_name in skill_rules.SPLASH, "target_effects": dict(target.get("effects", {})), "combo": combo,
    })


def _alert_species(battle: Battle, target_id: str) -> None:
    """A monster was attacked (hit or miss): the others of its species come after the heroes for the rest of the
    battle. Passive ones stay as they are"""
    species = battle.units[target_id]["name"]
    for unit_id, unit in battle.units.items():
        if unit_id != target_id and unit["team"] == "enemy" and unit["name"] == species and unit.get("ai", "passive") != "passive":
            unit["ai"] = "approach_and_attack"


def attack_tiles(battle: Battle, unit_id: str, skill_name: str) -> list[tuple[int, int]]:
    """Tiles the skill reaches from the unit's position (the client highlights them)."""
    unit = battle.units[unit_id]
    skill = skill_of(battle, unit, skill_name)
    kind = skill.get("target", "enemy")
    if _any_direction(skill_name, skill):
        tiles = [(col, row) for col in range(COLUMNS) for row in range(ROWS)
                 if reaches(unit["col"], unit["row"], col, row, skill_name, skill)]
        if kind == "ally":
            tiles.append((unit["col"], unit["row"]))
        return [tile for tile in tiles if battle.unit_at(*tile) is None] if kind == "ground" else tiles
    if kind in ("self", "allies"):
        return [(unit["col"], unit["row"])]
    if kind == "area":
        around = [(unit["col"] + col, unit["row"] + row) for col, row in AROUND]
        return [(unit["col"], unit["row"]), *[tile for tile in around if inside(*tile)]]
    tiles = []
    for distance in range(1, skill["range"] + 1):
        for delta_col, delta_row in NEIGHBOURS:
            col, row = unit["col"] + delta_col * distance, unit["row"] + delta_row * distance
            if inside(col, row):
                tiles.append((col, row))
    return tiles


# ---------- turns ----------
def _check_end(battle: Battle) -> None:
    """Defeat when the hero is dead; victory when every monster is dead."""
    if battle.winner is not None:
        return
    player_alive = any(u["team"] == "player" and u["hp"] > 0 for u in battle.units.values())
    enemy_alive = any(u["team"] == "enemy" and u["hp"] > 0 for u in battle.units.values())
    if not player_alive:
        battle.winner = "defeat"
    elif not enemy_alive:
        battle.winner = "victory"
    if battle.winner:
        entry = battle.add_log("end", result=battle.winner)
        battle.events.append({"type": "end", "winner": battle.winner, "log": [entry]})


def _begin_round(battle: Battle) -> list[str]:
    """A new round starts (the hero is next): the dead monsters leave the board."""
    gone = [uid for uid, unit in battle.units.items() if unit["team"] == "enemy" and unit["hp"] <= 0]
    for unit_id in gone:
        del battle.units[unit_id]
        battle.turn_order.remove(unit_id)
    battle.walls = [wall for wall in battle.walls if wall["until"] > battle.round]
    for unit in battle.units.values():   # effects that ran out
        unit_effects = unit.get("effects", {})
        for name in [name for name, until in unit_effects.items() if until <= battle.round]:
            del unit_effects[name]
    return gone


def _end_turn(battle: Battle) -> None:
    """Passes the turn to the next living unit and refills its AP."""
    removed: list[str] = []
    for _ in range(len(battle.turn_order)):
        battle.turn_index += 1
        if battle.turn_index >= len(battle.turn_order):
            battle.turn_index = 0
            battle.round += 1
            removed += _begin_round(battle)
        if battle.current_unit()["hp"] > 0:
            break
    unit = battle.current_unit()
    _refill_ap(unit)
    regen = _raised(unit, "Aqua Benedicta")
    if regen:
        _give_hp(battle, battle.current_unit_id, battle.current_unit_id, "Aqua Benedicta", regen, ambient=True)
    battle.events.append({"type": "turn", "unit": battle.current_unit_id, "round": battle.round,
                          "ap": unit["ap"], "bonus_ap": unit.get("bonus_ap", 0), "mp": unit["mp"], "ap_charge": unit["ap_charge"], "removed": removed,
                          "walls": wall_tiles(battle), "effects": dict(unit.get("effects", {}))})


def animation_seconds(events: list[dict]) -> float:
    """How long the client takes to play the events: the hero's turn clock only starts after that."""
    seconds = 0.0
    for event in events:
        if event["type"] == "move":
            seconds += (len(event["path"]) - 1) * WALK_SECONDS_PER_TILE + ENEMY_ACTION_SECONDS
        elif event["type"] in ("attack", "effect", "wall", "thaw", "heal"):
            seconds += ENEMY_ACTION_SECONDS
        elif event["type"] == "turn":
            seconds += ENEMY_ACTION_SECONDS
    return seconds


def _run_enemies(battle: Battle) -> None:
    """After the hero's turn: every monster plays, in order, until the hero's turn comes back (or the battle ends)."""
    while battle.winner is None and battle.current_unit()["team"] == "enemy":
        unit_id = battle.current_unit_id
        if has_effect(battle.units[unit_id], skill_rules.POISON):
            _poison(battle, unit_id)
            if battle.winner:
                return
            if battle.units[unit_id]["hp"] <= 0:
                _end_turn(battle)
                continue
        for _ in iter_ai_turn(battle, unit_id):
            if battle.winner:
                break
        if battle.winner:
            return
        _end_turn(battle)


def _poison(battle: Battle, unit_id: str) -> None:
    unit = battle.units[unit_id]
    _hurt(battle, unit["poisoned_by"], unit_id, skill_rules.POISON, _bonus(unit, skill_rules.POISON), False, False,
          ambient=True)
    _check_end(battle)


def end_hero_turn(battle: Battle) -> list[dict]:
    """The hero passes (or the clock ran out): the monsters play, then the hero's next turn starts. Returns the events."""
    battle.events = []
    if battle.winner is None and battle.hero_turn():
        _end_turn(battle)   # the next hero, or the monsters
        _run_enemies(battle)
    events, battle.events = battle.events, []
    _restart_clock(battle, events)
    return events


def _restart_clock(battle: Battle, events: list[dict]) -> None:
    """The hero's clock starts when the client has finished playing the events."""
    battle.turn_deadline = time.monotonic() + TURN_DURATION + animation_seconds(events)


def hero_action(battle: Battle, action: str, **params) -> list[dict]:
    """A move or an attack of the hero; raises BattleError when it is refused. Returns the events."""
    if battle.winner:
        raise BattleError("battle is over", 409)
    if not battle.hero_turn():
        raise BattleError("not your turn", 409)
    if time.monotonic() > battle.turn_deadline + TURN_GRACE:
        raise BattleError("turn expired", 409)
    battle.events = []
    actor = battle.current_unit_id
    if action == "move":
        result = perform_move(battle, actor, params["col"], params["row"])
    else:
        result = perform_attack(battle, actor, params["target_id"], params["skill"])
    events, battle.events = battle.events, []
    if not result["ok"]:
        raise BattleError(result["reason"])
    return events


def timeout_hero_turn(battle: Battle) -> list[dict]:
    """The client's clock reached zero: only valid when the server's deadline has really passed."""
    if battle.winner is None and battle.hero_turn() and time.monotonic() < battle.turn_deadline - TURN_GRACE:
        raise BattleError("the turn has time left", 409)
    return end_hero_turn(battle)


def time_left(battle: Battle) -> float:
    return max(0.0, battle.turn_deadline - time.monotonic())


# ---------- the monsters' AI (keep the names in sync with admin AI_MODES) ----------
def _main_skill(unit: dict) -> str:
    return unit["skills"][0]


def _nearest_enemy_id(battle: Battle, unit_id: str) -> str | None:
    me = battle.units[unit_id]
    candidates = [(manhattan(me["col"], me["row"], other["col"], other["row"]), other_id)
                  for other_id, other in battle.units.items()
                  if other["team"] != me["team"] and other["hp"] > 0 and not has_effect(other, "Hiding")]
    return min(candidates)[1] if candidates else None


def _best_approach_tile(battle: Battle, unit_id: str, target_id: str, skill_name: str):
    unit, target, skill = battle.units[unit_id], battle.units[target_id], battle.skills[skill_name]
    current_distance = manhattan(unit["col"], unit["row"], target["col"], target["row"])
    best_key, best_tile = None, None
    for (col, row), path in reachable_tiles(battle, unit_id).items():
        cost = len(path)
        can_hit_from_there = (in_range(col, row, target["col"], target["row"], skill["range"])
                              and unit["ap"] >= skill["ap_cost"])
        key = (0 if can_hit_from_there else 1, manhattan(col, row, target["col"], target["row"]), cost)
        if best_key is None or key < best_key:
            best_key, best_tile = key, (col, row)
    if best_key is None:
        return None
    if best_key[0] != 0 and best_key[1] >= current_distance:
        return None     # no improvement, better to stay put
    return best_tile


def passive(battle: Battle, unit_id: str):
    """Do nothing"""
    return
    yield


def attack_every_turn(battle: Battle, unit_id: str):
    """Attack the closest enemy when it is possible - do not move"""
    skill = _main_skill(battle.units[unit_id])
    while not battle.winner:
        target_id = _nearest_enemy_id(battle, unit_id)
        if target_id is None or not perform_attack(battle, unit_id, target_id, skill)["ok"]:
            return
        yield


def approach_and_attack(battle: Battle, unit_id: str):
    """If it does not reach the target, move; attack when it is possible and it has AP"""
    skill = _main_skill(battle.units[unit_id])
    target_id = _nearest_enemy_id(battle, unit_id)
    if target_id is None:
        return
    if not can_attack(battle, unit_id, target_id, skill)[0]:
        destination = _best_approach_tile(battle, unit_id, target_id, skill)
        if destination is not None:
            perform_move(battle, unit_id, *destination)
            yield
    yield from attack_every_turn(battle, unit_id)


def move_and_attack(battle: Battle, unit_id: str):
    """Wanders to a random reachable tile each turn. Once it has been attacked, it hits back at whoever hit it last
    whenever that unit is in range (and keeps wandering while it is not)."""
    unit = battle.units[unit_id]
    attacker_id = unit.get("attacked_by")
    attacker = battle.units.get(attacker_id)
    if attacker is not None and attacker["hp"] > 0:
        skill = _main_skill(unit)
        if can_attack(battle, unit_id, attacker_id, skill)[0]:
            while not battle.winner and perform_attack(battle, unit_id, attacker_id, skill)["ok"]:
                yield
            return
    reachable = list(reachable_tiles(battle, unit_id))
    if reachable:
        perform_move(battle, unit_id, *random.choice(reachable))
        yield


BEHAVIORS = {
    "passive": passive,
    "attack_every_turn": attack_every_turn,
    "approach_and_attack": approach_and_attack,
    "move_and_attack": move_and_attack,
}


def iter_ai_turn(battle: Battle, unit_id: str):
    unit = battle.units[unit_id]
    if has_effect(unit, skill_rules.FREEZE):   # frozen: the turn is lost and the ice breaks
        del unit["effects"][skill_rules.FREEZE]
        entry = battle.add_log("frozen", actor=unit["name"])
        battle.events.append({"type": "thaw", "unit": unit_id, "effects": dict(unit["effects"]), "log": [entry]})
        return
    mode = unit.get("ai", "passive")
    if has_effect(unit, "Provoke") and unit.get("skills"):   # a provoked monster comes after the hero
        mode = "approach_and_attack"
    yield from BEHAVIORS.get(mode, passive)(battle, unit_id)


# ---------- the registry of live battles ----------
BATTLES: dict[str, Battle] = {}


def register(battle: Battle) -> None:
    now = time.monotonic()
    for old_id in [bid for bid, old in BATTLES.items() if now - old.created > BATTLE_TTL]:
        del BATTLES[old_id]
    while len(BATTLES) >= MAX_BATTLES:
        del BATTLES[min(BATTLES, key=lambda bid: BATTLES[bid].created)]
    BATTLES[battle.id] = battle


def get(battle_id: str) -> Battle:
    battle = BATTLES.get(battle_id)
    if battle is None:
        raise BattleError("battle not found", 404)
    return battle


# ---------- what the client receives ----------
def damage_report(battle: Battle) -> list[dict]:
    """[{"name", "damage"}] for every monster of the hunt, in spawn order; repeated names get " 1", " 2"..."""
    report = [{"name": battle.monster_names[uid], "damage": damage} for uid, damage in battle.monster_damage.items()]
    counts: dict[str, int] = {}
    for entry in report:
        counts[entry["name"]] = counts.get(entry["name"], 0) + 1
    seen: dict[str, int] = {}
    for entry in report:
        if counts[entry["name"]] > 1:
            seen[entry["name"]] = seen.get(entry["name"], 0) + 1
            entry["name"] = f"{entry['name']} {seen[entry['name']]}"
    return report


def public_unit(unit: dict) -> dict:
    return {key: value for key, value in unit.items() if key not in ("attacked_by", "poisoned_by", "loot")}


def snapshot(battle: Battle, sheets: dict | None = None) -> dict:
    """The whole battle as the client draws it (`sheets`, the sprite descriptions, only at the start). During the hero's turn it also lists the tiles he can walk to (with
    the path) and the tiles each of his skills reaches, so the client needs no rules of its own."""
    state = {
        "id": battle.id, "map_id": battle.map_id, "board": BOARD,
        "units": {unit_id: public_unit(unit) for unit_id, unit in battle.units.items()},
        "turn_order": battle.turn_order, "current_unit": battle.current_unit_id, "round": battle.round,
        "winner": battle.winner, "turn_duration": TURN_DURATION, "time_left": round(time_left(battle), 1),
        "skills": battle.skills, "sheets": sheets or {}, "log": battle.log, "background_image": battle.background_image,
        "reachable": {}, "attack_tiles": {}, "walls": wall_tiles(battle),
    }
    if battle.hero_turn():
        actor = battle.current_unit_id
        hero = battle.units[actor]
        state["reachable"] = {f"{col},{row}": [list(tile) for tile in path]
                              for (col, row), path in reachable_tiles(battle, actor).items()}
        state["attack_tiles"] = {name: [list(tile) for tile in attack_tiles(battle, actor, name)]
                                 for name in hero["skills"]}
    return state
