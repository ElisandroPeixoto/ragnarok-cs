"""The tile grid the character walks on over each town map (docs/mapas-e-navegacao.md).

Same isometric tiles as the battle board, on a 1200x900 stage laid over the map image (4:3). Which ground can be
walked is drawn here as polygons over each image, so a new or redrawn map needs its entry here; a map without one
(a building's inside) has no walking. A large map gives the "width" of its own 4:3 stage."""
from functools import lru_cache

WIDTH, HEIGHT = 1200, 900
TILE_WIDTH, TILE_HEIGHT = 48, 24
ORIGIN_X, ORIGIN_Y = 600, -300
NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))

# map id -> walkable polygons, blocked polygons inside them (obstacles), where a new arrival stands, where each NPC
# stands and, by exit target, a point other than the marker's to walk to
MAPS = {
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
    # the whole island around the Academy, in one large image: a stage twice the usual width keeps the characters
    # in proportion to its houses; points are pixels of the image it was drawn on
    "academy_island": {
        "width": 2400,
        "drawn_on": (2000, 1496),
        "walk": [
            # the clearing by the huts, north
            [(640, 235), (700, 225), (770, 235), (800, 280), (810, 340), (805, 420), (800, 470), (745, 470),
             (740, 410), (700, 380), (640, 350), (625, 300)],
            # the north road, down to the stairs of the walled square
            [(745, 440), (800, 440), (800, 560), (795, 700), (800, 800), (830, 870), (870, 915), (905, 945),
             (870, 980), (815, 930), (778, 870), (760, 800), (753, 700), (755, 560), (746, 500)],
            # stairs and the walled square
            [(880, 915), (935, 848), (990, 885), (935, 960)],
            [(875, 750), (1125, 595), (1455, 805), (1150, 975), (975, 885), (925, 855), (875, 825)],
            # from the foot of the stairs to the port
            [(870, 915), (905, 970), (820, 1012), (740, 1065), (680, 1115), (620, 1100), (660, 1035), (740, 990),
             (820, 945)],
            # the ground by the houses above the cliffs, west
            [(125, 525), (155, 495), (200, 505), (255, 575), (265, 650), (300, 690), (380, 715), (500, 690),
             (520, 710), (470, 745), (430, 775), (400, 810), (385, 880), (420, 920), (535, 920), (575, 975),
             (655, 1015), (710, 1045), (790, 1055), (790, 1100), (720, 1145), (690, 1185), (600, 1115),
             (500, 1062), (420, 1045), (390, 1000), (390, 955), (330, 930), (250, 860), (160, 785), (145, 700),
             (130, 600)],
            # the pier
            [(420, 1038), (458, 1058), (322, 1148), (285, 1125)],
            [(420, 1052), (462, 1048), (778, 1252), (745, 1285), (403, 1080)],
            [(545, 1138), (590, 1165), (485, 1240), (472, 1285), (368, 1265), (374, 1232), (440, 1212)],
            [(735, 1252), (778, 1275), (652, 1368), (618, 1345)],
            # the south road, past the houses to the lighthouse
            [(690, 1105), (790, 1085), (850, 1175), (905, 1215), (900, 1278), (800, 1250), (720, 1180)],
            [(800, 1150), (900, 1217), (1000, 1243), (1133, 1263), (1267, 1277), (1400, 1257), (1533, 1203),
             (1600, 1137), (1667, 1070), (1700, 1030), (1767, 950), (1813, 850), (1845, 772), (1890, 772),
             (1857, 883), (1803, 963), (1750, 1050), (1670, 1150), (1567, 1270), (1467, 1317), (1333, 1350),
             (1200, 1357), (1100, 1337), (1000, 1303), (900, 1277), (800, 1250)],
            # the spur by the corner tower
            [(1500, 845), (1548, 858), (1605, 915), (1655, 955), (1720, 1012), (1695, 1055), (1645, 1010),
             (1585, 960), (1535, 918), (1500, 882)],
        ],
        "block": [
            [(1118, 725), (1165, 668), (1282, 752), (1282, 792), (1235, 815), (1118, 752)],   # the Academy
            [(1037, 830), (1090, 798), (1145, 830), (1090, 868)],   # fountain
            [(1000, 778), (1033, 778), (1033, 822), (1000, 822)],   # statue
            [(988, 702), (1022, 702), (1022, 745), (988, 745)],   # potted trees
            [(1118, 918), (1153, 918), (1153, 962), (1118, 962)],
            [(1225, 850), (1275, 850), (1275, 888), (1225, 888)],   # the big tree
            [(150, 545), (215, 525), (255, 575), (240, 608), (160, 608)],   # houses
            [(498, 640), (560, 598), (597, 680), (540, 702)],
            [(398, 815), (425, 805), (497, 852), (462, 897), (400, 878)],
            [(453, 990), (500, 975), (532, 1020), (492, 1050), (455, 1032)],
            [(690, 1128), (738, 1128), (738, 1170), (690, 1170)],   # the lone tree
            [(1190, 1188), (1295, 1185), (1295, 1262), (1215, 1292), (1188, 1262)],   # the house by the south road
        ],
        "spawn": (600, 1010),
        "npcs": {"Hostess": (990, 870), "Sailor": (505, 1085)},
        "points": {"academy": (1200, 830), "training_field_1": (776, 520)},
    },
}


def tile_center(col: int, row: int, size: dict) -> tuple[float, float]:
    return size["origin_x"] + (col - row) * TILE_WIDTH / 2, size["origin_y"] + (col + row) * TILE_HEIGHT / 2


def stage(data: dict) -> dict:
    """The map's 4:3 stage and where tile (0, 0) falls on it"""
    width = data.get("width", WIDTH)
    return {"width": width, "height": width * HEIGHT // WIDTH, "origin_x": width // 2,
            "origin_y": ORIGIN_Y * width // WIDTH}


def _on_stage(data: dict, point) -> tuple[float, float]:
    """A point as written in MAPS, in stage pixels"""
    size = stage(data)
    drawn_width, drawn_height = data.get("drawn_on", (size["width"], size["height"]))
    return point[0] * size["width"] / drawn_width, point[1] * size["height"] / drawn_height


def _inside(x: float, y: float, polygon: list) -> bool:
    inside = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


@lru_cache
def walkable(map_id: str) -> frozenset:
    """The map's walkable tiles that are connected to its spawn point (so nothing listed is out of reach)"""
    data = MAPS[map_id]
    size = stage(data)
    walk, block = ([[_on_stage(data, point) for point in polygon] for polygon in data[key]] for key in ("walk", "block"))
    tiles = set()
    for col in range(-30, size["width"] // 16):
        for row in range(-30, size["width"] // 16):
            x, y = tile_center(col, row, size)
            if (0 < x < size["width"] and 0 < y < size["height"] and any(_inside(x, y, p) for p in walk)
                    and not any(_inside(x, y, p) for p in block)):
                tiles.add((col, row))
    reached = {_nearest(tiles, _on_stage(data, data["spawn"]), size)}
    queue = list(reached)
    while queue:
        col, row = queue.pop()
        for delta_col, delta_row in NEIGHBOURS:
            step = (col + delta_col, row + delta_row)
            if step in tiles and step not in reached:
                reached.add(step)
                queue.append(step)
    return frozenset(reached)


def _nearest(tiles, point, size) -> tuple[int, int]:
    def distance(tile):
        x, y = tile_center(*tile, size)
        return (x - point[0]) ** 2 + (y - point[1]) ** 2, tile
    return min(tiles, key=distance)


def build_grid(map_id: str, places: list, npcs: list) -> dict | None:
    """What the map screen needs to walk: the stage, the free tiles and the tile of each exit, area and NPC.
    `places` are MapPlaceModel rows and `npcs` NpcModel rows."""
    data = MAPS.get(map_id)
    if data is None:
        return None
    size = stage(data)
    width, height = size["width"], size["height"]
    free = set(walkable(map_id))
    # NPCs take their tile; one without an entry here stands by its area (or the spawn point)
    by_id = {place.id: place for place in places}
    npc_tiles = {}
    for npc in npcs:
        place = by_id.get(npc.place_id)
        drawn = data["npcs"].get(npc.name)
        point = _on_stage(data, drawn) if drawn else (
            (place.x * width, place.y * height) if place else _on_stage(data, data["spawn"]))
        tile = _nearest(free, point, size)
        npc_tiles[npc.name] = tile
        free.discard(tile)
    points = {target: _on_stage(data, point) for target, point in data.get("points", {}).items()}
    place_tiles = {str(place.id): _nearest(free, points.get(place.target_map_id) or (place.x * width, place.y * height), size)
                   for place in places}
    return {
        **size,
        "tile_width": TILE_WIDTH, "tile_height": TILE_HEIGHT,
        "tiles": sorted(free), "places": place_tiles, "npcs": npc_tiles,
        "spawn": _nearest(free, _on_stage(data, data["spawn"]), size),
    }
