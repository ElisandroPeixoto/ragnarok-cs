from collections import deque
from services.battle_geometry import is_inside_board
from services.battle_state import BattleState
from services.battle_log import LogEntry
from services.battle_animation import play, face_towards, start_walk, damage_popup, popup_alive


NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))   # walk only along rows/columns (no diagonals)


def manhattan(col1: int, row1: int, col2: int, row2: int) -> int:
    return abs(col1 - col2) + abs(row1 - row2)


def in_range(col: int, row: int, target_col: int, target_row: int, skill_range: int) -> bool:
    """Target aligned on the same col or row"""
    delta_col, delta_row = abs(col - target_col), abs(row - target_row)
    if delta_col != 0 and delta_row != 0:
        return False
    return 1 <= delta_col + delta_row <= skill_range


# ATTACK

def can_attack(state: BattleState, attacker_id: str, target_id: str, skill_name: str) -> tuple[bool, str]:
    if state.winner:
        return False, "battle is over"
    if state.current_unit_id != attacker_id:
        return False, "not this unit's turn"

    attacker = state.units[attacker_id]
    target = state.units.get(target_id)
    skill = state.skills.get(skill_name)

    if skill is None or skill_name not in attacker.get("skills", []):
        return False, "unit does not know this skill"
    if target is None or target["hp"] <= 0:
        return False, "invalid target"
    if attacker["team"] == target["team"]:
        return False, "cannot attack an ally"
    if attacker["ap"] < skill["ap_cost"]:
        return False, "not enough AP"
    if not in_range(attacker["col"], attacker["row"], target["col"], target["row"], skill["range"]):
        return False, "target out of range"
    return True, ""


def perform_attack(state: BattleState, attacker_id: str, target_id: str, skill_name: str) -> dict:
    ok, reason = can_attack(state, attacker_id, target_id, skill_name)
    if not ok:
        return {"ok": False, "reason": reason}

    attacker = state.units[attacker_id]
    target = state.units[target_id]
    skill = state.skills[skill_name]

    attacker["ap"] -= skill["ap_cost"]
    dealt = min(skill["damage"], target["hp"])   # the HP actually removed (an overkill counts only what was left)
    target["hp"] = max(0, target["hp"] - skill["damage"])
    if attacker["team"] == "player" and target["team"] == "enemy":
        state.monster_damage[target_id] += dealt
    elif target["team"] == "player":
        state.damage_taken += dealt

    face_towards(attacker, target["col"], target["row"])
    play(attacker, "attack")
    if target["hp"] == 0:
        play(target, "dead")
    else:
        face_towards(target, attacker["col"], attacker["row"])
        play(target, "hurt")
        if target["team"] == "enemy":
            target["attacked_by"] = attacker_id   # who hit it last (the "move_and_attack" mode hits back at them)

    state.damage_popups = [popup for popup in state.damage_popups if popup_alive(popup)]
    state.damage_popups.append(damage_popup(target, skill["damage"], from_player=attacker["team"] == "player"))
    state.log.add(LogEntry(round=state.round, kind="attack", actor=attacker["name"], target=target["name"],
                           skill=skill_name, damage=skill["damage"]))

    target_dead = target["hp"] == 0
    if target_dead:
        state.log.add(LogEntry(round=state.round, kind="defeat", target=target["name"]))
        if attacker["team"] == "player" and target["team"] == "enemy":
            gained = target.get("exp_reward", 0)   # worked out by the backend; paid only if the hero wins
            state.kills.append(target["name"])
            state.exp_pending += gained
            state.log.add(LogEntry(round=state.round, kind="exp", actor=attacker["name"], exp=gained))
        state.check_battle_end()

    return {"ok": True, "reason": "", "damage": skill["damage"], "target_dead": target_dead}


def get_attack_tiles(state: BattleState, unit_id: str, skill_name: str) -> list[tuple[int, int]]:
    """Tiles the skill reaches from the current position (to highlight in the UI)."""
    unit = state.units[unit_id]
    skill_range = state.skills[skill_name]["range"]
    tiles = []
    for distance in range(1, skill_range + 1):
        for delta_col, delta_row in NEIGHBOURS:
            col, row = unit["col"] + delta_col * distance, unit["row"] + delta_row * distance
            if is_inside_board(col, row, state.board):
                tiles.append((col, row))
    return tiles


# MOVEMENT

def find_path(state: BattleState, unit_id: str, col: int, row: int) -> list[tuple[int, int]] | None:
    """Shortest path (BFS) to the tile, avoiding obstacles and living units.
    List of tiles without the starting one (len = AP cost); None if there is no path."""
    unit = state.units[unit_id]
    start, goal = (unit["col"], unit["row"]), (col, row)
    blocked = set(state.board.blocked_tiles)
    blocked.update((other["col"], other["row"]) for other_id, other in state.units.items()
                   if other_id != unit_id and other["hp"] > 0)

    came_from = {start: None}
    queue = deque([start])
    while queue and goal not in came_from:
        current = queue.popleft()
        for delta_col, delta_row in NEIGHBOURS:
            neighbour = (current[0] + delta_col, current[1] + delta_row)
            if (neighbour in came_from or neighbour in blocked
                    or not is_inside_board(*neighbour, state.board)):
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


def can_move(state: BattleState, unit_id: str, col: int, row: int) -> tuple[bool, str, int]:
    """Returns (ok, reason, AP cost). Cost = 1 AP by tile of the shortest path"""
    if state.winner:
        return False, "battle is over", 0
    if state.current_unit_id != unit_id:
        return False, "not this unit's turn", 0

    unit = state.units[unit_id]
    if (col, row) == (unit["col"], unit["row"]):
        return False, "already on this tile", 0
    if not is_inside_board(col, row, state.board):
        return False, "outside the board", 0
    if (col, row) in state.board.blocked_tiles:
        return False, "tile is blocked", 0

    occupant = state.unit_at(col, row)
    if occupant is not None and occupant != unit_id:
        return False, "tile is occupied", 0

    path = find_path(state, unit_id, col, row)
    if path is None:
        return False, "no path to this tile", 0
    cost = len(path)
    if cost > unit["ap"]:
        return False, "not enough AP", cost
    return True, "", cost


def perform_move(state: BattleState, unit_id: str, col: int, row: int) -> dict:
    """Validates and starts the walk: col/row jump to the destination, the animation walks tile by tile."""
    ok, reason, cost = can_move(state, unit_id, col, row)
    if not ok:
        return {"ok": False, "reason": reason, "tiles": 0}

    unit = state.units[unit_id]
    start_walk(unit, find_path(state, unit_id, col, row))
    unit["ap"] -= cost

    state.log.add(LogEntry(round=state.round, kind="move", actor=unit["name"],
                           tiles=cost, dest=(col, row)))
    return {"ok": True, "reason": "", "tiles": cost}
