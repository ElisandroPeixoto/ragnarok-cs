"""The tile grid the character walks on over each town map (docs/mapas-e-navegacao.md).

Same isometric tiles as the battle board. Each map's image, stage and walkable tiles are made from the client's map
files by tools/render_ro_map.py (or from an exported 3D scenery by tools/render_scene.py) and kept in core/maps_data; a map without an entry here has no walking."""
import json
from functools import lru_cache
from pathlib import Path
from core.inn import bed_points

TILE_WIDTH, TILE_HEIGHT = 48, 24

# map id -> file in core/maps_data
MAPS = {
    "novice_academy_1f": "iz_ac01.json",
    "novice_academy_2f": "iz_ac02.json",
    "training_field": "clareira.json",
    "training_field_2": "clareira_2.json",
    "novice_island": "novice_island.json",
    "izlude": "izlude.json",
}


@lru_cache
def generated(map_id: str) -> dict:
    """Stage, spawn point (pixels) and tiles of a map"""
    path = Path(__file__).with_name("maps_data") / MAPS[map_id]
    return json.loads(path.read_text(encoding="utf-8"))


def _nearest(tiles, point, grid: dict) -> tuple[int, int]:
    def distance(tile):
        col, row = tile
        x = grid["origin_x"] + (col - row) * TILE_WIDTH / 2
        y = grid["origin_y"] + (col + row) * TILE_HEIGHT / 2
        return (x - point[0]) ** 2 + (y - point[1]) ** 2, tile
    return min(tiles, key=distance)


def _tile_at(point, grid: dict) -> tuple[float, float]:
    """Where a point of the stage is in tile coordinates, walkable or not (a bed is not)"""
    across = (point[0] - grid["origin_x"]) / (TILE_WIDTH / 2)
    down = (point[1] - grid["origin_y"]) / (TILE_HEIGHT / 2)
    # fractions of a tile, so the sleeper lies in the middle of the mattress
    return round((down + across) / 2, 2), round((down - across) / 2, 2)


def build_grid(map_id: str, places: list, npcs: list) -> dict | None:
    """What the map screen needs to walk: the stage, the free tiles and the tile of each exit, area and NPC.
    `places` are MapPlaceModel rows and `npcs` NpcModel rows."""
    if map_id not in MAPS:
        return None
    made = generated(map_id)
    stage = {key: made[key] for key in ("width", "height", "origin_x", "origin_y")}
    width, height = stage["width"], stage["height"]
    free = {tuple(tile) for tile in made["tiles"]}
    # NPCs take their tile, the one nearest to their area (or to the spawn point)
    by_id = {place.id: place for place in places}
    npc_tiles = {}
    for npc in npcs:
        place = by_id.get(npc.place_id)
        point = (place.x * width, place.y * height) if place else made["spawn"]
        tile = _nearest(free, point, stage)
        npc_tiles[npc.name] = tile
        free.discard(tile)
    place_tiles = {str(place.id): _nearest(free, (place.x * width, place.y * height), stage) for place in places}
    # portals of the map into itself: stepping on `at` brings the character out at `to`
    warps = [{"at": _nearest(free, warp["at"], stage), "to": warp["to"]} for warp in made.get("warps", [])]
    entrances = {warp["at"] for warp in warps}
    for warp in warps:
        warp["to"] = _nearest(free - entrances, warp["to"], stage)
    return {
        **stage,
        "warps": warps,
        "tile_width": TILE_WIDTH, "tile_height": TILE_HEIGHT,
        "tiles": sorted(free), "places": place_tiles, "npcs": npc_tiles,
        "beds": [_tile_at(point, stage) for point in bed_points(map_id)],   # where a sleeper wakes up (core/inn.py)
        "spawn": _nearest(free, made["spawn"], stage),
        "front": made.get("front"),   # what stands or hangs over the characters, in pieces of one picture
        "water": made.get("water"),   # a map with an animated sea: the picture to lay over it and the animation
        "minimap": made.get("minimap"),   # a small picture of the map and the stage rectangle it covers
    }
