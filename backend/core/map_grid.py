"""The tile grid the character walks on over each town map (docs/mapas-e-navegacao.md).

Same isometric tiles as the battle board, on a 1200x900 stage laid over the map image (4:3). Which ground can be
walked is drawn here as polygons over each image, so a new or redrawn map needs its entry here; a map without one
(a building's inside) has no walking."""
import json
from functools import lru_cache
from pathlib import Path

WIDTH, HEIGHT = 1200, 900
TILE_WIDTH, TILE_HEIGHT = 48, 24
ORIGIN_X, ORIGIN_Y = 600, -300
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))

# map id -> walkable polygons, blocked polygons inside them (obstacles), where a new arrival stands, where each NPC
# stands and, by exit target, a point other than the marker's to walk to
MAPS = {
    # drawn from the client's map files: stage and tiles come ready from tools/render_ro_map.py
    "training_grounds": {"file": "new_1-2_evt.json", "npcs": {}},
    "training_grounds_1f": {"file": "iz_ac01.json", "npcs": {}},
    "training_grounds_2f": {"file": "iz_ac02.json", "npcs": {}},
    "training_field_1": {
        "walk": [
            # the clearing by the huts
            [(455, 215), (560, 265), (640, 215), (765, 235), (810, 320), (770, 410), (660, 450), (625, 500),
             (530, 500), (490, 420), (400, 390), (330, 390), (305, 350), (400, 300), (450, 300)],
            # path south
            [(530, 470), (625, 470), (600, 600), (590, 700), (610, 900), (525, 900), (545, 780), (550, 690), (535, 580)],
            # path north-east
            [(740, 320), (900, 270), (1040, 200), (1095, 130), (1110, 0), (1200, 0), (1200, 90), (1150, 180),
             (1070, 260), (960, 320), (840, 390), (760, 400)],
        ],
        "block": [
            [(475, 245), (535, 220), (575, 270), (505, 295)],   # first hut
            [(565, 205), (625, 205), (625, 260), (565, 255)],   # second hut
            [(625, 225), (670, 230), (665, 260), (625, 250)],   # crates
        ],
        "spawn": (590, 415),
        "npcs": {"Trainer": (575, 315)},
    },
    "training_field_2": {
        "walk": [
            [(515, 195), (880, 190), (945, 300), (960, 420), (950, 560), (900, 600), (850, 600), (800, 545),
             (730, 570), (690, 510), (640, 565), (590, 580), (540, 545), (500, 600), (400, 610), (365, 690),
             (300, 690), (300, 520), (390, 440), (400, 340), (495, 290)],
            # path south-west
            [(300, 640), (375, 640), (310, 730), (230, 790), (120, 850), (60, 900), (0, 900), (0, 830), (90, 790),
             (190, 730), (260, 680)],
            # path south-east
            [(860, 560), (945, 560), (975, 640), (1050, 700), (1120, 750), (1140, 830), (1060, 830), (1000, 760),
             (920, 700), (880, 620)],
        ],
        "block": [
            [(575, 225), (640, 190), (745, 190), (745, 240), (760, 260), (755, 295), (705, 285), (690, 240),
             (640, 240), (625, 295), (575, 290)],   # hut, cart and crates
        ],
        "spawn": (650, 420),
        "npcs": {},
    },
    "training_field_3": {
        "walk": [
            [(540, 200), (900, 200), (950, 320), (960, 500), (930, 570), (840, 610), (760, 660), (690, 650),
             (640, 605), (580, 610), (520, 570), (430, 590), (300, 590), (300, 520), (380, 450), (440, 350),
             (480, 300), (545, 280)],
            # path west
            [(0, 610), (130, 590), (240, 560), (320, 540), (340, 590), (250, 620), (120, 650), (0, 690)],
        ],
        "block": [
            [(640, 200), (710, 200), (770, 215), (765, 245), (830, 260), (830, 295), (760, 295), (710, 260),
             (640, 270)],   # bushes, hut and crates
        ],
        "spawn": (660, 420),
        "npcs": {},
    },
    "academy_port": {
        "walk": [
            # the ground above the cliffs
            [(170, 0), (420, 0), (430, 160), (520, 200), (600, 200), (640, 260), (720, 300), (800, 330),
             (870, 330), (880, 440), (820, 490), (830, 580), (880, 600), (700, 505), (560, 400), (480, 345),
             (420, 320), (440, 260), (380, 215), (280, 160), (200, 80)],
            # road to the north-east
            [(830, 330), (900, 260), (960, 190), (1020, 110), (1080, 30), (1140, 40), (1060, 140), (1000, 230),
             (940, 320), (900, 350)],
            # road east of the houses
            [(820, 420), (990, 440), (1010, 560), (1200, 620), (1200, 680), (1000, 660), (880, 630), (800, 560)],
            # the pier: stairs, long walk, the branches by the two ships
            [(845, 590), (900, 610), (850, 680), (795, 660)],
            [(410, 385), (465, 360), (610, 460), (710, 530), (860, 620), (830, 670), (690, 580), (580, 500),
             (450, 420)],
            [(310, 455), (420, 385), (460, 420), (420, 500), (370, 500)],
            [(830, 630), (860, 660), (760, 740), (715, 755), (695, 715), (780, 670)],
            [(620, 490), (665, 515), (560, 580), (520, 640), (445, 650), (415, 610), (460, 575), (530, 560)],
        ],
        "block": [
            [(830, 510), (915, 475), (940, 550), (870, 590), (835, 560)],   # the house by the pier
            [(865, 345), (950, 345), (1000, 400), (990, 440), (870, 420)],   # the stone house
        ],
        "spawn": (640, 535),
        "npcs": {"Sailor": (590, 515)},
        "points": {"academy_square": (975, 180)},   # down the road, clear of the zoom buttons
    },
    "academy_square": {
        "walk": [
            # the walled square
            [(225, 420), (225, 385), (505, 205), (590, 250), (700, 340), (800, 400), (910, 465), (905, 490),
             (550, 665), (355, 555), (290, 515), (225, 470)],
            # stairs down to the west road
            [(290, 500), (370, 540), (310, 640), (230, 615), (240, 570)],
            # the west road, from the north edge to the south-west corner
            [(90, 0), (185, 0), (170, 120), (160, 250), (190, 400), (215, 500), (260, 600), (280, 640),
             (200, 660), (120, 710), (60, 790), (0, 830), (0, 710), (80, 660), (160, 600), (115, 450),
             (75, 300), (80, 120)],
            [(180, 590), (300, 590), (290, 650), (200, 660)],
            # the east road, reached past the corner tower
            [(870, 455), (965, 490), (1010, 540), (1060, 600), (1130, 640), (1200, 690), (1200, 760), (1100, 700),
             (1000, 620), (940, 540), (870, 500)],
            [(1100, 660), (1160, 680), (1090, 800), (1010, 900), (940, 900), (1040, 780)],
        ],
        "block": [
            [(510, 340), (575, 275), (690, 350), (705, 440), (640, 465), (540, 420), (510, 385)],   # the Academy
            [(420, 450), (480, 430), (545, 465), (530, 510), (480, 525), (420, 490)],   # fountain
            [(375, 410), (415, 410), (415, 465), (375, 465)],   # statue
            [(360, 320), (400, 320), (400, 365), (360, 365)],   # potted trees
            [(510, 590), (555, 590), (555, 635), (510, 635)],
            [(625, 500), (700, 500), (700, 545), (625, 545)],   # the big tree
        ],
        "spawn": (460, 555),
        "npcs": {"Hostess": (370, 500)},
        "points": {"academy": (590, 455)},   # the Academy's door
    },
    "academy_lighthouse": {
        "walk": [
            # the road from the south-west up to the lighthouse
            [(430, 355), (490, 360), (455, 470), (420, 560), (360, 650), (300, 720), (240, 800), (160, 900),
             (80, 900), (170, 780), (230, 700), (290, 630), (340, 560), (380, 480), (410, 410)],
            # the branch to the west
            [(0, 440), (50, 450), (110, 530), (180, 590), (290, 650), (270, 710), (170, 660), (90, 590), (0, 500)],
        ],
        "block": [],
        "spawn": (330, 640),
        "npcs": {},
    },
}


def tile_center(col: int, row: int) -> tuple[float, float]:
    return ORIGIN_X + (col - row) * TILE_WIDTH / 2, ORIGIN_Y + (col + row) * TILE_HEIGHT / 2


def _inside(x: float, y: float, polygon: list) -> bool:
    inside = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


@lru_cache
def generated(map_id: str) -> dict:
    """Stage, spawn point and tiles of a map made by tools/render_ro_map.py"""
    path = Path(__file__).with_name("maps_data") / MAPS[map_id]["file"]
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def walkable(map_id: str) -> frozenset:
    """The map's walkable tiles that are connected to its spawn point (so nothing listed is out of reach)"""
    data = MAPS[map_id]
    if "file" in data:
        return frozenset(tuple(tile) for tile in generated(map_id)["tiles"])
    tiles = set()
    for col in range(-5, 70):
        for row in range(-5, 70):
            x, y = tile_center(col, row)
            if (0 < x < WIDTH and 0 < y < HEIGHT and any(_inside(x, y, p) for p in data["walk"])
                    and not any(_inside(x, y, p) for p in data["block"])):
                tiles.add((col, row))
    reached = {_nearest(tiles, data["spawn"])}
    queue = list(reached)
    while queue:
        col, row = queue.pop()
        for delta_col, delta_row in NEIGHBOURS:
            step = (col + delta_col, row + delta_row)
            if step in tiles and step not in reached:
                reached.add(step)
                queue.append(step)
    return frozenset(reached)


def _nearest(tiles, point, origin=(ORIGIN_X, ORIGIN_Y)) -> tuple[int, int]:
    def distance(tile):
        x, y = tile_center(*tile)
        x, y = x + origin[0] - ORIGIN_X, y + origin[1] - ORIGIN_Y
        return (x - point[0]) ** 2 + (y - point[1]) ** 2, tile
    return min(tiles, key=distance)


def build_grid(map_id: str, places: list, npcs: list) -> dict | None:
    """What the map screen needs to walk: the stage, the free tiles and the tile of each exit, area and NPC.
    `places` are MapPlaceModel rows and `npcs` NpcModel rows."""
    data = MAPS.get(map_id)
    if data is None:
        return None
    stage = {"width": WIDTH, "height": HEIGHT, "origin_x": ORIGIN_X, "origin_y": ORIGIN_Y}
    if "file" in data:
        made = generated(map_id)
        stage = {key: made[key] for key in stage}
        data = {**data, "spawn": made["spawn"]}
    width, height = stage["width"], stage["height"]
    origin = (stage["origin_x"], stage["origin_y"])
    free = set(walkable(map_id))
    # NPCs take their tile; one without an entry here stands by its area (or the spawn point)
    by_id = {place.id: place for place in places}
    npc_tiles = {}
    for npc in npcs:
        place = by_id.get(npc.place_id)
        point = data["npcs"].get(npc.name) or ((place.x * width, place.y * height) if place else data["spawn"])
        tile = _nearest(free, point, origin)
        npc_tiles[npc.name] = tile
        free.discard(tile)
    points = data.get("points", {})
    place_tiles = {str(place.id): _nearest(free, points.get(place.target_map_id) or (place.x * width, place.y * height), origin)
                   for place in places}
    return {
        **stage,
        "tile_width": TILE_WIDTH, "tile_height": TILE_HEIGHT,
        "tiles": sorted(free), "places": place_tiles, "npcs": npc_tiles,
        "spawn": _nearest(free, data["spawn"], origin),
    }
