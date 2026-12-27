"""The groups of monsters on a hunting ground (docs/sistema-de-combate.md): the player hunts the group they pick.
How many groups there are, where they stand and who is in each are rolled here; they live in memory, shared by the
map's visitors, until hunted down or someone arrives on the map again."""
import random
import uuid
from dataclasses import dataclass
from core.battle_rules import MIN_MONSTERS, MAX_MONSTERS
from core.party import MAX_COMPANIONS

MIN_SPOTS, MAX_SPOTS = 3, 6
APART = 8    # tiles wanted between two groups
CLEAR = 4    # tiles kept free around the NPCs, the ways out and the arrival point


@dataclass
class Spot:
    id: str
    tile: tuple[int, int]
    monsters: list[int]   # monster ids
    extras: list[int]     # one more per companion in the party (rolled beforehand, so what is seen is what is fought)

    def fighting(self, party_size: int) -> list[int]:
        return self.monsters + self.extras[:party_size - 1]


SPOTS: dict[str, list[Spot]] = {}
_wanted: dict[str, int] = {}


def _apart(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def _anchor(grid: dict, spots: list[Spot]) -> tuple[int, int]:
    busy = [*grid["places"].values(), *grid["npcs"].values(), grid["spawn"]]
    tiles = [tile for tile in grid["tiles"] if all(_apart(tile, other) >= CLEAR for other in busy)] or grid["tiles"]
    for distance in (APART, APART // 2):
        free = [tile for tile in tiles if all(_apart(tile, spot.tile) >= distance for spot in spots)]
        if free:
            return tuple(random.choice(free))
    return tuple(random.choice(tiles))


def spots_of(map_id: str, spawns: list, grid: dict) -> list[Spot]:
    """The map's groups, rolling the missing ones. `spawns` are the map's MapMonsterModel rows: each monster is drawn
    by its spawn_rate."""
    spawns = [spawn for spawn in spawns if spawn.spawn_rate > 0]
    known = {spawn.monster_id for spawn in spawns}
    spots = [spot for spot in SPOTS.get(map_id, []) if known.issuperset(spot.monsters + spot.extras)]
    if spawns:
        if map_id not in _wanted:
            _wanted[map_id] = random.randint(MIN_SPOTS, MAX_SPOTS)
        ids, weights = [spawn.monster_id for spawn in spawns], [spawn.spawn_rate for spawn in spawns]
        while len(spots) < _wanted[map_id]:
            spots.append(Spot(uuid.uuid4().hex[:8], _anchor(grid, spots),
                              random.choices(ids, weights, k=random.randint(MIN_MONSTERS, MAX_MONSTERS)),
                              random.choices(ids, weights, k=MAX_COMPANIONS)))
    SPOTS[map_id] = spots
    return spots


def reset(map_id: str) -> None:
    """A character arrived on the map: its groups are rolled anew"""
    SPOTS.pop(map_id, None)
    _wanted.pop(map_id, None)


def find(map_id: str, spot_id: str) -> Spot | None:
    return next((spot for spot in SPOTS.get(map_id, []) if spot.id == spot_id), None)


def remove(map_id: str, spot_id: str) -> None:
    """A group hunted down: another one (or a few) shows up the next time the map is looked at"""
    if find(map_id, spot_id):
        SPOTS[map_id] = [spot for spot in SPOTS[map_id] if spot.id != spot_id]
        _wanted[map_id] = random.randint(MIN_SPOTS, MAX_SPOTS)
