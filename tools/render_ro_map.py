"""Draws a Ragnarok Online map (.gnd ground, .rsw scene, .rsm models, .gat walk cells) as one town map image, seen as
the game's camera sees it (facing north, tilted down, without perspective), and lists the walkable tiles over it.

    python tools/render_ro_map.py <folder with <name>.gnd/.gat/.rsw, models/ and textures/> <name> \
        --image assets/maps/<name>.jpg --grid backend/core/maps_data/<name>.json --spawn 127,130 --point Sailor=195,210

--spawn and --point take game coordinates (x to the east, y to the north); they are printed back in image pixels.
World units here are .gat cells; heights grow downwards, as in the client's files.
"""
import argparse
import json
import math
import os
import struct

import numpy as np
from PIL import Image

MIN_WIDTH, MARGIN = 2400, 240        # the smallest image (4:3) and the room left around the walkable ground
TILE_WIDTH, TILE_HEIGHT = 48, 24        # the game's tiles (backend/core/map_grid.py)
WIDTH = HEIGHT = ORIGIN_X = ORIGIN_Y = 0   # the image, which is also the walking stage: set by stage()
CELL = 16                               # image pixels per .gat cell
PITCH = math.radians(50)                # how far the camera looks down
SAMPLING = 1.5                          # drawn larger, then shrunk
WATER_COLOR = (30, 32, 105)


def stage(width: float) -> None:
    global WIDTH, HEIGHT, ORIGIN_X, ORIGIN_Y
    WIDTH = max(MIN_WIDTH, int(math.ceil(width / 48)) * 48)
    HEIGHT = WIDTH * 3 // 4
    ORIGIN_X, ORIGIN_Y = WIDTH // 2, -WIDTH // 4


def text(raw: bytes) -> str:
    return raw.split(b"\0")[0].decode("cp949", "replace")


class Reader:
    def __init__(self, path: str):
        with open(path, "rb") as file:
            self.data = file.read()
        self.at = 0

    def take(self, layout: str):
        values = struct.unpack_from("<" + layout, self.data, self.at)
        self.at += struct.calcsize("<" + layout)
        return values

    def one(self, layout: str):
        return self.take(layout)[0]

    def name(self, size: int) -> str:
        return text(self.take(f"{size}s")[0])


def find(root: str, relative: str) -> str | None:
    """The file under `root`, whatever the case of its folders and name"""
    path = root
    for part in relative.replace("\\", "/").split("/"):
        entry = next((each for each in os.listdir(path) if each.lower() == part.lower()), None) if os.path.isdir(path) else None
        if entry is None:
            return None
        path = os.path.join(path, entry)
    return path


class Textures:
    def __init__(self, root: str):
        self.root, self.cache = root, {}

    def get(self, name: str) -> np.ndarray | None:
        """RGBA pixels; magenta is the client's transparent color"""
        if name not in self.cache:
            path = find(self.root, name)
            if path is None:
                self.cache[name] = None
            else:
                pixels = np.array(Image.open(path).convert("RGBA"))
                key = (pixels[..., 0] > 250) & (pixels[..., 1] < 5) & (pixels[..., 2] > 250)
                pixels[key, 3] = 0
                self.cache[name] = pixels
        return self.cache[name]


# ---------- files ----------
def read_gat(path: str):
    file = Reader(path)
    file.take("4sBB")
    width, height = file.take("ii")
    cells = np.frombuffer(file.data, dtype=[("h", "<f4", 4), ("type", "<u4")], count=width * height, offset=file.at)
    return width, height, cells["h"].reshape(height, width, 4) / 5, cells["type"].reshape(height, width)


def read_gnd(path: str) -> dict:
    file = Reader(path)
    magic, major, minor = file.take("4sBB")
    assert magic == b"GRGN" and (major, minor) == (1, 7), "only .gnd 1.7 is read"
    width, height, _zoom = file.take("iif")
    count, size = file.take("ii")
    textures = [file.name(size) for _ in range(count)]
    lightmaps, _, _, _ = file.take("iiii")
    lightmap = np.frombuffer(file.data, np.uint8, lightmaps * 256, file.at).reshape(lightmaps, 256)
    file.at += lightmaps * 256
    surfaces = []
    for _ in range(file.one("i")):
        uv = file.take("8f")
        texture, light = file.take("hH")
        file.take("4B")
        surfaces.append((np.array([uv[:4], uv[4:]]).T, texture, light))
    cells = np.frombuffer(file.data, dtype=[("h", "<f4", 4), ("faces", "<i4", 3)], count=width * height, offset=file.at)
    return {"width": width, "height": height, "textures": textures, "surfaces": surfaces,
            "shadow": lightmap[:, :64].reshape(-1, 8, 8), "color": lightmap[:, 64:].reshape(-1, 8, 8, 3),
            "h": cells["h"].reshape(height, width, 4) / 5, "faces": cells["faces"].reshape(height, width, 3)}


def read_rsw(path: str) -> dict:
    file = Reader(path)
    magic, major, minor = file.take("4sBB")
    version = major * 10 + minor
    assert magic == b"GRSW" and version == 21, "only .rsw 2.1 is read"
    file.take("40s40s40s40s")
    water = file.one("f") / 5
    file.take("ifffi")
    longitude, latitude = file.take("ii")
    diffuse, ambient = np.array(file.take("3f")), np.array(file.take("3f"))
    file.take("f4i")
    models = []
    for _ in range(file.one("i")):
        kind = file.one("i")
        if kind == 1:
            file.take("40sifi")
            name = file.name(80)
            file.take("80s")
            position, rotation, scale = (np.array(file.take("3f")) for _ in range(3))
            models.append((name, position / 5, rotation, scale / 5))
        else:
            file.at += {2: 108, 3: 188 + 4, 4: 116}[kind]   # light, sound, effect
    return {"water": water, "longitude": longitude, "latitude": latitude,
            "diffuse": diffuse, "ambient": ambient, "models": models}


def read_rsm(path: str) -> dict:
    file = Reader(path)
    magic, major, minor = file.take("4sBB")
    assert magic == b"GRSM" and (major, minor) == (1, 4), f"only .rsm 1.4 is read: {path}"
    file.take("iiB16s")
    textures = [file.name(40) for _ in range(file.one("i"))]
    file.take("40s")
    nodes = []
    for _ in range(file.one("i")):
        node = {"name": file.name(40), "parent": file.name(40)}
        node["textures"] = [textures[file.one("i")] for _ in range(file.one("i"))]
        node["mat3"] = np.array(file.take("9f")).reshape(3, 3).T
        node["offset"], node["position"] = np.array(file.take("3f")), np.array(file.take("3f"))
        angle = file.one("f")
        axis = np.array(file.take("3f"))
        node["scale"] = np.array(file.take("3f"))
        node["vertices"] = np.array([file.take("3f") for _ in range(file.one("i"))])
        node["uvs"] = np.array([file.take("I2f")[1:] for _ in range(file.one("i"))])
        node["faces"] = []
        for _ in range(file.one("i")):
            face = file.take("3H3HHHii")
            node["faces"].append((face[0:3], face[3:6], face[6]))
        keys = [file.take("i4f") for _ in range(file.one("i"))]
        node["rotation"] = quaternion(keys[0][1:]) if keys else axis_angle(axis, angle)
        nodes.append(node)
    return {"nodes": nodes}


# ---------- another arrangement ----------
def rearrange(pieces: list, width, height, heights, types, gnd: dict, scene: dict):
    """The map cut in pieces and put together again (--layout): each takes a rectangle of .gat cells ("from": x0, y0,
    x1, y1, the last two excluded) and moves it ("move": dx, dy, even, as a ground tile is 2 cells). A rectangle may
    be taken more than once; what no piece takes is left out; where two meet, ground that is walked on wins over ground
    that is not, and otherwise the later piece does."""
    new_types = np.ones_like(types)                    # 1: blocked
    new_heights = heights.copy()
    new_h, new_faces = gnd["h"].copy(), np.full_like(gnd["faces"], -1)
    models = []
    source = {}                                        # new ground tile -> the tile it was
    walked = set()                                     # new ground tiles with a cell one can walk on
    offset = np.array([gnd["width"], 0, gnd["height"]], float)
    for each in pieces:
        x0, y0, x1, y1 = each["from"]
        dx, dy = each["move"]
        assert not (x0 % 2 or y0 % 2 or x1 % 2 or y1 % 2 or dx % 2 or dy % 2), f"odd numbers in {each}"
        for y in range(y0, min(y1, height)):
            for x in range(x0, min(x1, width)):
                if 0 <= x + dx < width and 0 <= y + dy < height and types[y, x] == 0:
                    new_types[y + dy, x + dx], new_heights[y + dy, x + dx] = 0, heights[y, x]
        for row in range(y0 // 2, min(y1 // 2, gnd["height"])):
            for column in range(x0 // 2, min(x1 // 2, gnd["width"])):
                if (gnd["faces"][row, column] >= 0).any():
                    to = (row + dy // 2, column + dx // 2)
                    walk = (types[row * 2:row * 2 + 2, column * 2:column * 2 + 2] == 0).any()
                    if to in walked and not walk:
                        continue
                    if walk:
                        walked.add(to)
                    new_h[to], new_faces[to] = gnd["h"][row, column], gnd["faces"][row, column]
                    source[to] = (row, column)
        for name, position, rotation, scale in scene["models"]:
            east, _, north = position + offset
            if x0 <= east < x1 and y0 <= north < y1:
                models.append((name, position + np.array([dx, 0, dy], float), rotation, scale))
    # a wall joins a tile to its neighbor to the north or east: where the neighbor changed, it would be a wrong one
    for (row, column), (was_row, was_column) in source.items():
        for face, north, east in ((1, 1, 0), (2, 0, 1)):
            if source.get((row + north, column + east)) != (was_row + north, was_column + east):
                new_faces[row, column, face] = -1
    return (new_heights, new_types, {**gnd, "h": new_h, "faces": new_faces}, {**scene, "models": models})


# ---------- transforms (4x4, column vectors) ----------
def translate(vector) -> np.ndarray:
    matrix = np.eye(4)
    matrix[:3, 3] = vector
    return matrix


def linear(part: np.ndarray) -> np.ndarray:
    matrix = np.eye(4)
    matrix[:3, :3] = part
    return matrix


def axis_angle(axis: np.ndarray, angle: float) -> np.ndarray:
    length = np.linalg.norm(axis)
    if length < 1e-6:
        return np.eye(3)
    x, y, z = axis / length
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * cross + (1 - math.cos(angle)) * cross @ cross


def quaternion(q) -> np.ndarray:
    x, y, z, w = np.array(q) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def apply(matrix: np.ndarray, points: np.ndarray) -> np.ndarray:
    return points @ matrix[:3, :3].T + matrix[:3, 3]


def model_faces(model: dict):
    """(texture name, 3 points, 3 uvs) of the model, standing on its origin"""
    nodes = model["nodes"]
    placed = []

    def walk(node, parent, seen):
        matrix = parent @ translate(node["position"]) @ linear(node["rotation"]) @ linear(np.diag(node["scale"]))
        own = matrix @ (translate(node["offset"]) if len(nodes) > 1 else np.eye(4)) @ linear(node["mat3"])
        placed.append((node, own))
        for child in nodes:
            if child["parent"] == node["name"] and child["name"] not in seen:
                walk(child, matrix, seen | {child["name"]})

    walk(nodes[0], np.eye(4), {nodes[0]["name"]})
    everything = np.concatenate([apply(own, node["vertices"]) for node, own in placed if len(node["vertices"])])
    low, high = everything.min(0), everything.max(0)
    ground = translate([-(low[0] + high[0]) / 2, -high[1], -(low[2] + high[2]) / 2])
    for node, own in placed:
        if not len(node["vertices"]):
            continue
        points = apply(ground @ own, node["vertices"])
        for vertices, uvs, texture in node["faces"]:
            yield node["textures"][texture], points[list(vertices)], node["uvs"][list(uvs)]


# ---------- drawing ----------
class Camera:
    def __init__(self, center_x: float, center_up: float, scale: float):
        self.x, self.up, self.scale = center_x, center_up, scale

    def project(self, points: np.ndarray) -> np.ndarray:
        """world (x, height downwards, north) -> (screen x, screen y, nearness)"""
        x, up, north = points[:, 0], -points[:, 1], points[:, 2]
        screen = np.empty((len(points), 3))
        screen[:, 0] = WIDTH / 2 * self.scale + (x - self.x) * CELL * self.scale
        upward = north * math.sin(PITCH) + up * math.cos(PITCH)
        screen[:, 1] = HEIGHT / 2 * self.scale - (upward - self.up) * CELL * self.scale
        screen[:, 2] = up * math.sin(PITCH) - north * math.cos(PITCH)
        return screen


def raster(screen: np.ndarray, width: int, height: int):
    """The pixels of a triangle: (rows slice, columns slice, inside mask, 3 barycentric weights) or None"""
    (x0, y0), (x1, y1), (x2, y2) = screen[:, :2]
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    left, right = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 2, width)
    top, bottom = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 2, height)
    if abs(area) < 1e-9 or left >= right or top >= bottom:
        return None
    px = np.arange(left, right) + 0.5
    py = (np.arange(top, bottom) + 0.5)[:, None]
    w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / area
    w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / area
    w0 = 1 - w1 - w2
    inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    return (slice(top, bottom), slice(left, right), inside, (w0, w1, w2)) if inside.any() else None


class Canvas:
    def __init__(self, width: int, height: int, background=WATER_COLOR):
        self.width, self.height = width, height
        self.color = np.empty((height, width, 3), np.uint8)
        self.color[:] = background
        self.depth = np.full((height, width), -np.inf, np.float32)
        self.owner = np.full((height, width), -1, np.int32)   # which model each pixel shows (-1: ground)
        self.drawing = -1
        self.sea = np.zeros((height, width), bool)            # where the water was painted

    def triangle(self, screen, uvs, texture, shade, lightmap=None, spare=None):
        """`lightmap` is (3 lightmap coordinates in pixels, shadow 8x8, color 8x8x3) for the ground; `spare` marks
        pixels this triangle must not cover"""
        hit = raster(screen, self.width, self.height)
        if hit is None:
            return
        rows, columns, inside, weights = hit
        depth = sum(w * z for w, z in zip(weights, screen[:, 2]))
        seen = inside & (depth > self.depth[rows, columns])
        if spare is not None:
            seen &= ~spare[rows, columns]
        if not seen.any():
            return
        w = np.stack([weight[seen] for weight in weights], 1)
        uv = w @ uvs
        tall, wide = texture.shape[:2]
        texels = texture[(np.mod(uv[:, 1], 1.0001) * (tall - 1) + 0.5).astype(int).clip(0, tall - 1),
                         (np.mod(uv[:, 0], 1.0001) * (wide - 1) + 0.5).astype(int).clip(0, wide - 1)]
        opaque = texels[:, 3] > 127
        color = texels[:, :3] * shade
        if lightmap is not None:
            at, shadow, tint = lightmap
            spot = (w @ at).clip(0, 7)
            column, row = spot[:, 0].astype(int), spot[:, 1].astype(int)
            color = color * (shadow[row, column, None] / 255) + tint[row, column]
        ys, xs = np.nonzero(seen)
        ys, xs = ys[opaque] + rows.start, xs[opaque] + columns.start
        self.color[ys, xs] = color[opaque].clip(0, 255).astype(np.uint8)
        self.depth[ys, xs] = depth[seen][opaque]
        self.owner[ys, xs] = self.drawing


def light(scene: dict):
    """A function of a face normal: the color factor of the map's sun"""
    latitude, longitude = math.radians(scene["latitude"]), math.radians(scene["longitude"])
    sun = np.array([math.sin(latitude) * math.sin(longitude), -math.cos(latitude),
                    math.sin(latitude) * math.cos(longitude)])

    def shade(points: np.ndarray) -> np.ndarray:
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        length = np.linalg.norm(normal)
        if length < 1e-9:
            return np.ones(3)
        normal /= length
        # towards the camera, whichever way the face was wound
        if normal @ np.array([0, -math.sin(PITCH), -math.cos(PITCH)]) < 0:
            normal = -normal
        return np.minimum(scene["ambient"] + scene["diffuse"] * max(normal @ sun, 0), 1)

    return shade


def ground_faces(gnd: dict):
    """(4 points, surface) of every ground tile and wall; corners are ordered SW, SE, NW, NE"""
    h, faces = gnd["h"], gnd["faces"]
    for row in range(gnd["height"]):
        for column in range(gnd["width"]):
            west, east, south, north = column * 2, column * 2 + 2, row * 2, row * 2 + 2
            top, front, side = faces[row, column]
            here = h[row, column]
            if top >= 0:
                yield np.array([(west, here[0], south), (east, here[1], south),
                                (west, here[2], north), (east, here[3], north)]), gnd["surfaces"][top]
            if front >= 0 and row + 1 < gnd["height"]:
                after = h[row + 1, column]
                yield np.array([(west, here[2], north), (east, here[3], north),
                                (west, after[0], north), (east, after[1], north)]), gnd["surfaces"][front]
            if side >= 0 and column + 1 < gnd["width"]:
                after = h[row, column + 1]
                yield np.array([(east, here[3], north), (east, here[1], south),
                                (east, after[2], north), (east, after[0], south)]), gnd["surfaces"][side]


def draw(folder: str, gnd: dict, scene: dict, camera: Camera, sea: bool, floor=None, level=0.0,
         objects: list | None = None) -> tuple[Image.Image, Canvas]:
    """The map's picture, and the canvas it was drawn on; `objects` gets the world points of each model drawn"""
    textures = Textures(os.path.join(folder, "textures"))
    canvas = Canvas(int(WIDTH * camera.scale), int(HEIGHT * camera.scale), WATER_COLOR if sea else (0, 0, 0))
    shade = light(scene)
    inner = np.array([(1, 1), (7, 1), (1, 7), (7, 7)], float)   # the lightmap's border repeats its neighbors

    for points, (uvs, texture, lightmap) in ground_faces(gnd):
        pixels = textures.get(gnd["textures"][texture]) if texture >= 0 else None
        if pixels is None:
            continue
        screen = camera.project(points)
        color = shade(points[:3])
        # an inside map is cut open: what rises well above the floor (the black around the rooms) does not hide it
        spare = floor if points[:, 1].min() < level - 3 else None
        for corners in ([0, 1, 2], [1, 3, 2]):
            canvas.triangle(screen[corners], uvs[corners], pixels, color,
                            (inner[corners], gnd["shadow"][lightmap], gnd["color"][lightmap]), spare)

    # water: a flat, rippled sheet over whatever lies below its level (heights grow downwards)
    print("ground done", flush=True)
    step = 1000
    size = canvas.depth.shape
    for top in range(0, size[0] if sea else 0, step):
        ys, xs = np.mgrid[top:min(top + step, size[0]), 0:size[1]]
        level = -scene["water"]
        upward = (HEIGHT / 2 * camera.scale - ys) / (CELL * camera.scale) + camera.up
        north = (upward - level * math.cos(PITCH)) / math.sin(PITCH)
        east = (xs - WIDTH / 2 * camera.scale) / (CELL * camera.scale) + camera.x
        depth = level * math.sin(PITCH) - north * math.cos(PITCH)
        band = canvas.depth[top:top + step]
        wet = depth > band
        ripple = (np.sin(east * 1.7 + np.sin(north * 0.9) * 2) * np.sin(north * 2.3 + np.sin(east * 0.6) * 2))
        water = np.array(WATER_COLOR) + (ripple[..., None] * 7)
        below = canvas.color[top:top + step]
        seabed = np.isfinite(band)[..., None]
        mixed = np.where(seabed, water * 0.82 + below * 0.18, water)
        below[wet] = mixed[wet].clip(0, 255).astype(np.uint8)
        band[wet] = depth[wet]
        canvas.sea[top:top + step] = wet
    print("water done", flush=True)

    models, missing = {}, set()
    offset = np.array([gnd["width"], 0, gnd["height"]], float)
    for name, position, rotation, scale in scene["models"]:
        if name not in models:
            path = find(os.path.join(folder, "models"), name)
            models[name] = list(model_faces(read_rsm(path))) if path else None
            if path is None:
                missing.add(name)
        if models[name] is None:
            continue
        rx, ry, rz = np.radians(rotation)
        place = (translate(position + offset) @ linear(axis_angle(np.array([0, 0, 1.0]), rz))
                 @ linear(axis_angle(np.array([1.0, 0, 0]), rx)) @ linear(axis_angle(np.array([0, 1.0, 0]), ry))
                 @ linear(np.diag(scale)))
        if objects is not None:
            canvas.drawing = len(objects)
            objects.append(apply(place, np.concatenate([points for _, points, _ in models[name]])))
        for texture, points, uvs in models[name]:
            pixels = textures.get(texture)
            if pixels is None:
                missing.add(texture)
                continue
            world = apply(place, points)
            canvas.triangle(camera.project(world), uvs, pixels, shade(world))
    print(f"models done: {len(scene['models'])} placed, missing files: {sorted(missing) or 'none'}", flush=True)
    return Image.fromarray(canvas.color).resize((WIDTH, HEIGHT), Image.LANCZOS), canvas


def cutout(canvas: Canvas) -> Image.Image:
    """The picture with the open sea see-through (the water nothing stands in front of), to lay over an animated one"""
    alpha = np.where(canvas.sea & (canvas.owner < 0), 0, 255).astype(np.uint8)
    picture = Image.fromarray(np.dstack([canvas.color, alpha]), "RGBA").convert("RGBa")
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS).convert("RGBA")


# ---------- minimap ----------
def minimap(folder: str, out: str, camera: Camera, width: int, height: int) -> dict:
    """The client's minimap.png without its frame and its red mark, and the stage rectangle that picture covers (for the
    "you are here" dot). The client centers the map in the picture, the longer side filling it."""
    picture = Image.open(os.path.join(folder, "minimap.png")).convert("RGB")
    size = picture.width
    scale = size / max(width, height)                     # minimap pixels per cell
    left, top = (size - width * scale) / 2, (size - height * scale) / 2
    pixels = np.array(picture)
    red = (pixels[..., 0] > 245) & (pixels[..., 1] < 12) & (pixels[..., 2] < 12)
    around = sum(np.roll(np.roll(red, dy, 0), dx, 1).astype(int) for dy in range(-2, 3) for dx in range(-2, 3))
    ys, xs = np.nonzero(red & (around >= 15))             # the mark is a solid dot; single red pixels are the map's
    if len(xs) and xs.max() - xs.min() < 20 and ys.max() - ys.min() < 20:      # covered with what lies beside it
        x0, x1, y0, y1 = xs.min() - 4, xs.max() + 5, ys.min() - 4, ys.max() + 5
        pixels[y0:y1, x0:x1] = pixels[y0:y1, x1:x1 + (x1 - x0)]
    box = (math.ceil(left) + 2, 9, int(size - left) - 1, size - 8)             # inside the client's frame
    Image.fromarray(pixels).crop(box).save(out)

    def stage_point(x: float, y: float):
        east, north = (x - left) / scale, height - (y - top) / scale
        return (WIDTH / 2 + (east - camera.x) * CELL, HEIGHT / 2 - (north * math.sin(PITCH) - camera.up) * CELL)

    (x0, y0), (x1, y1) = stage_point(box[0], box[1]), stage_point(box[2], box[3])
    return {"image": "maps/" + os.path.basename(out), "x": round(x0), "y": round(y0),
            "width": round(x1 - x0), "height": round(y1 - y0), "size": [box[2] - box[0], box[3] - box[1]]}


# ---------- what covers the character ----------
TALL, HANGING = 1.0, 5.5              # heights above the floor, in cells: worth covering; over every head
BODY_WIDTH, BODY_HEIGHT = 50, 90      # the room a character takes above its feet, in image pixels
BAND, ATLAS_WIDTH = TILE_HEIGHT // 2, 2048     # depth steps: half a tile


def front_layers(canvas: Canvas, objects: list, camera: Camera, heights: np.ndarray, types: np.ndarray, tiles: list,
                 tallest: float = TALL):
    """The pieces of the picture to draw over the characters: an atlas of them and, for each piece,
    [atlas x, atlas y, width, height, x, y, depth]. Each pixel of a model is as deep as the ground right under it, so a
    character covers what stands north of its feet and is covered by what stands south; what hangs from the ceiling
    covers everyone."""
    ground = np.zeros(len(objects))                  # heights grow downwards
    tall, hanging = np.zeros(len(objects), bool), np.zeros(len(objects), bool)
    for number, points in enumerate(objects):
        low, high = points.min(0), points.max(0)
        column = int(np.clip((low[0] + high[0]) / 2, 0, heights.shape[1] - 1))
        row = int(np.clip(low[2], 0, heights.shape[0] - 1))
        ground[number] = heights[row, column].mean()
        # a bridge stands on the sea bed, but its floor is the deck: never lower than what is walked on within it
        under = (slice(max(int(low[2]), 0), max(int(high[2]) + 1, 0)), slice(max(int(low[0]), 0), max(int(high[0]) + 1, 0)))
        walked = heights[under][types[under] == 0]
        if walked.size:
            ground[number] = min(ground[number], float(np.median(walked)))
        tall[number] = ground[number] - low[1] >= tallest
        hanging[number] = ground[number] - high[1] >= HANGING

    front = (canvas.owner >= 0) & tall[canvas.owner]
    rows, columns = np.nonzero(front)
    owners = canvas.owner[rows, columns]
    # back from the picture to the world: how far north each pixel is, then where the ground under it shows
    upward = camera.up + (HEIGHT / 2 * camera.scale - (rows + 0.5)) / (CELL * camera.scale)
    north = upward * math.sin(PITCH) - canvas.depth[rows, columns] * math.cos(PITCH)
    base = HEIGHT / 2 - (north * math.sin(PITCH) - ground[owners] * math.cos(PITCH) - camera.up) * CELL
    over_all = (HEIGHT + 1) // BAND + 1
    bands = np.full(canvas.owner.shape, -1, np.int32)
    bands[rows, columns] = np.where(hanging[owners], over_all, np.clip(base // BAND, 0, over_all - 1))

    feet = np.array([tile_center(*tile) for tile in tiles])
    pieces = []
    # only what can ever be over a character is kept: the bodies standing north of each depth, added as the depth grows
    bodies = np.zeros(canvas.owner.shape, bool)
    order_of_feet, painted = feet[np.argsort(feet[:, 1])], 0
    for band in np.unique(bands[front]):
        depth = int(band) * BAND + BAND // 2
        while painted < len(order_of_feet) and order_of_feet[painted, 1] < depth:
            x, y = order_of_feet[painted]
            bodies[max(int((y - BODY_HEIGHT - 10) * camera.scale), 0):int((y + 6) * camera.scale),
                   max(int((x - BODY_WIDTH) * camera.scale), 0):int((x + BODY_WIDTH) * camera.scale)] = True
            painted += 1
        ys, xs = np.nonzero((bands == band) & bodies)
        if not len(xs):
            continue
        order = np.argsort(xs, kind="stable")
        ys, xs = ys[order], xs[order]
        cuts = np.nonzero(np.diff(xs) > 12)[0] + 1      # pieces apart are kept apart
        for run_y, run_x in zip(np.split(ys, cuts), np.split(xs, cuts)):
            left, top = (int(value / camera.scale) // 2 * 2 for value in (run_x.min(), run_y.min()))  # whole samples
            right, bottom = (min(int(math.ceil((value + 1) / camera.scale / 2)) * 2, size)
                             for value, size in zip((run_x.max(), run_y.max()), (WIDTH, HEIGHT)))
            covered = ((feet[:, 1] < depth) & (feet[:, 0] > left - BODY_WIDTH / 2) & (feet[:, 0] < right + BODY_WIDTH / 2)
                       & (feet[:, 1] > top) & (feet[:, 1] - BODY_HEIGHT < bottom))
            if not covered.any():
                continue
            box = (slice(int(top * camera.scale), int(bottom * camera.scale)),
                   slice(int(left * camera.scale), int(right * camera.scale)))
            mine = bands[box] == band
            # one sample into the neighbouring bands, or a faint seam shows between them
            mine = (mine | np.roll(mine, 1, 0) | np.roll(mine, -1, 0)) & front[box] & bodies[box]
            picture = Image.fromarray(np.dstack([canvas.color[box], mine.astype(np.uint8) * 255]), "RGBA").convert("RGBa")
            picture = picture.resize((right - left, bottom - top), Image.LANCZOS).convert("RGBA")
            pieces.append((picture, left, top, depth))

    # packed in rows, the tallest first
    pieces.sort(key=lambda piece: -piece[0].height)
    x, y, row_height, placed = 0, 0, 0, []
    for picture, left, top, depth in pieces:
        if x + picture.width > ATLAS_WIDTH:
            x, y, row_height = 0, y + row_height + 2, 0
        placed.append((picture, [x, y, picture.width, picture.height, left, top, depth]))
        x, row_height = x + picture.width + 2, max(row_height, picture.height)
    atlas = Image.new("RGBA", (ATLAS_WIDTH, y + row_height))
    for picture, part in placed:
        atlas.paste(picture, (part[0], part[1]))
    print(f"front: {len(placed)} pieces, atlas {atlas.size}")
    return atlas, [part for _, part in placed]


# ---------- walking ----------
def walk_mask(width, height, heights, types, camera: Camera, scale: float = 1) -> np.ndarray:
    """Which image pixels are ground one can walk on, from the .gat cells (the nearest wins)"""
    camera = Camera(camera.x, camera.up, scale)
    wide, tall = int(WIDTH * scale), int(HEIGHT * scale)
    mask = np.zeros((tall, wide), bool)
    depth = np.full((tall, wide), -np.inf, np.float32)
    for y in range(height):
        for x in range(width):
            if types[y, x] != 0:
                continue
            h = heights[y, x]
            screen = camera.project(np.array([(x, h[0], y), (x + 1, h[1], y), (x, h[2], y + 1), (x + 1, h[3], y + 1)], float))
            for corners in ([0, 1, 2], [1, 3, 2]):
                hit = raster(screen[corners], wide, tall)
                if hit is None:
                    continue
                rows, columns, inside, weights = hit
                near = sum(w * z for w, z in zip(weights, screen[corners][:, 2]))
                seen = inside & (near > depth[rows, columns])
                depth[rows, columns][seen] = near[seen]
                mask[rows, columns][seen] = True
    return mask


def tile_center(column: int, row: int):
    return ORIGIN_X + (column - row) * TILE_WIDTH / 2, ORIGIN_Y + (column + row) * TILE_HEIGHT / 2


def walkable_tiles(mask: np.ndarray, spawn) -> list:
    """The tiles standing on walkable ground, connected to the spawn point"""
    free = set()
    for column in range(-50, WIDTH // 16 + 20):
        for row in range(-50, WIDTH // 16 + 20):
            x, y = tile_center(column, row)
            if not (12 <= x < WIDTH - 12 and 12 <= y < HEIGHT - 12):
                continue
            if mask[int(y), int(x)]:   # where the feet go; asking for more would close the narrow aisles
                free.add((column, row))
    queue = [min(free, key=lambda tile: math.dist(tile_center(*tile), spawn))]
    reached = set(queue)
    while queue:
        column, row = queue.pop()
        for step in ((column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1)):
            if step in free and step not in reached:
                reached.add(step)
                queue.append(step)
    print(f"tiles: {len(reached)} reachable of {len(free)}")
    return sorted(reached)


def coordinates(value: str):
    x, y = value.split(",")
    return float(x), float(y)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("name")
    parser.add_argument("--image", required=True)
    parser.add_argument("--grid", required=True)
    parser.add_argument("--spawn", type=coordinates, required=True)
    parser.add_argument("--no-water", action="store_true", help="an inside map: black around it, no sea")
    parser.add_argument("--point", action="append", default=[], help="NAME=x,y in game coordinates")
    parser.add_argument("--front", help="also write the tall things (.webp) the character walks behind or under")
    parser.add_argument("--tall", type=float, default=TALL,
                        help="height above the floor, in cells, from which something covers the character (--front)")
    parser.add_argument("--cutout", help="also write the picture with the open sea see-through (.webp), for an animated sea")
    parser.add_argument("--water", help="the animated sea (.webp in assets/maps) laid under --cutout; goes with it")
    parser.add_argument("--water-tile", type=float, default=220, help="stage pixels one repetition of the sea covers")
    parser.add_argument("--minimap", help="also write the client's minimap (.png), with where it lies on the stage")
    parser.add_argument("--layout", help="put the map together another way (.json, see rearrange())")
    parser.add_argument("--floor", type=lambda text: [int(v) for v in text.split(",")], action="append", default=[],
                        help="x0,y0,x1,y1 in stage pixels: ground to walk on that the .gat blocks (may repeat)")
    args = parser.parse_args()

    base = os.path.join(args.folder, args.name)
    width, height, heights, types = read_gat(base + ".gat")
    gnd, scene = read_gnd(base + ".gnd"), read_rsw(base + ".rsw")
    if args.layout:
        with open(args.layout, encoding="utf-8") as file:
            heights, types, gnd, scene = rearrange(json.load(file), width, height, heights, types, gnd, scene)

    # center the view on the walkable area
    ys, xs = np.nonzero(types == 0)
    upward = ys * math.sin(PITCH) - heights[ys, xs].mean(1) * math.cos(PITCH)
    across, tall = (xs.max() - xs.min() + 1) * CELL, (upward.max() - upward.min() + 1) * CELL
    stage(max(across + 2 * MARGIN, (tall + 2 * MARGIN) * 4 / 3))
    camera = Camera((xs.min() + xs.max() + 1) / 2, float(upward.min() + upward.max()) / 2, SAMPLING)

    floor, level = None, 0.0
    if args.no_water:
        floor = walk_mask(width, height, heights, types, camera, SAMPLING)
        level = float(np.median(heights[types == 0]))
    objects = []
    picture, canvas = draw(args.folder, gnd, scene, camera, not args.no_water, floor, level, objects)
    picture.save(args.image, quality=86)

    def pixel(x: float, y: float):
        h = heights[int(y), int(x)].mean()
        screen = Camera(camera.x, camera.up, 1).project(np.array([(x + 0.5, h, y + 0.5)]))[0]
        return round(float(screen[0])), round(float(screen[1]))

    mask = walk_mask(width, height, heights, types, camera)
    if args.no_water:   # inside maps have aisles narrower than a tile: widen the walkable ground a little
        mask = mask | np.roll(mask, 10, 1) & np.roll(mask, -10, 1) | np.roll(mask, 8, 1) | np.roll(mask, -8, 1)
    for left, top, right, bottom in args.floor:
        mask[top:bottom, left:right] = True
    spawn = pixel(*args.spawn)
    points = {name: pixel(*coordinates(at)) for name, at in (each.split("=") for each in args.point)}
    tiles = walkable_tiles(mask, spawn)
    front = None
    if args.front:
        atlas, parts = front_layers(canvas, objects, camera, heights, types, tiles, args.tall)
        atlas.save(args.front, quality=90)
        front = {"image": "maps/" + os.path.basename(args.front), "size": atlas.size, "parts": parts}
    water = None
    if args.cutout:
        cutout(canvas).save(args.cutout, quality=86)
        water = {"over": "maps/" + os.path.basename(args.cutout), "animation": "maps/" + os.path.basename(args.water),
                 "tile": args.water_tile}
    mini = minimap(args.folder, args.minimap, camera, width, height) if args.minimap else None
    os.makedirs(os.path.dirname(args.grid), exist_ok=True)
    with open(args.grid, "w", encoding="utf-8") as file:
        json.dump({"width": WIDTH, "height": HEIGHT, "origin_x": ORIGIN_X, "origin_y": ORIGIN_Y,
                   "spawn": spawn, **({"front": front} if front else {}),
                   **({"water": water} if water else {}),
                   **({"minimap": mini} if mini else {}), "tiles": tiles},
                  file, separators=(",", ":"))
    print("spawn", spawn, "points", points)


if __name__ == "__main__":
    main()
