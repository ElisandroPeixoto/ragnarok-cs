"""Draws an exported 3D scenery (cena.json + cena.bin + texturas/) as one town map image, seen as the other maps are
(facing north, tilted down, without perspective), and lists the walkable tiles over it.

    python tools/render_scene.py <scene folder> --image assets/maps/<name>.jpg --grid backend/core/maps_data/<name>.json

The scene's axes: x to the east, y up, z to the south; `obstaculos` are the trunks and rocks. A flat scenery (the
clearing) has its ground at y = 0; one with `relevo` (an island) has hills, `blocos` under its buildings, a boat and a
sea at y = 0. A larger stage is asked for with --width, --unit and --south:

    python tools/render_scene.py <novice_island>/web/ilha --image assets/maps/novice_island.jpg \
        --grid backend/core/maps_data/novice_island.json --width 1600 --unit 5.5 --south 15 --spawn 0,37
"""
import argparse
import json
import math
import os
import shutil

import numpy as np
from PIL import Image

from render_ro_map import PITCH, TILE_HEIGHT, TILE_WIDTH, raster

WIDTH, HEIGHT = 1200, 900               # the walking stage
ORIGIN_X, ORIGIN_Y = WIDTH // 2, -WIDTH // 4
UNIT = 4.5                              # stage pixels per scene unit
SOUTH = 0.0                             # the scene's z in the middle of the stage
IMAGE_SCALE, SAMPLING = 2, 3            # the image is this much larger than the stage, and is drawn larger still
BACKGROUND = (22, 34, 18)
CANOPY = 18                             # the southern strip hidden under the tree tops in front of it, in scene units
BODY = 2.0                              # how close to a trunk the character may stand, in scene units


def project(points: np.ndarray) -> np.ndarray:
    """scene (x, y, z) -> (stage x, stage y, nearness)"""
    x, up, south = points[:, 0], points[:, 1], points[:, 2]
    return np.stack([WIDTH / 2 + x * UNIT,
                     HEIGHT / 2 + ((south - SOUTH) * math.sin(PITCH) - up * math.cos(PITCH)) * UNIT,
                     up * math.sin(PITCH) + south * math.cos(PITCH)], 1)


def load(folder: str) -> tuple[dict, np.ndarray]:
    with open(os.path.join(folder, "cena.json"), encoding="utf-8") as file:
        scene = json.load(file)
    return scene, np.fromfile(os.path.join(folder, "cena.bin"), "<f4").reshape(-1, 9)   # position, uv, normal, alpha


def draw(folder: str, scene: dict | None = None, vertices: np.ndarray | None = None,
         layers: dict | None = None) -> Image.Image:
    """The scenery as a picture; `scene` and `vertices` replace the folder's own (the textures stay).

    Given `layers`, its "cutout" gets the same picture with the open sea see-through, to lay over an animated one."""
    if scene is None:
        scene, vertices = load(folder)
    scale = SAMPLING                      # stage pixels drawn per stage pixel (1.5x the final image)
    width, height = WIDTH * scale, HEIGHT * scale
    color = np.empty((height, width, 3), np.float32)
    color[:] = BACKGROUND
    depth = np.full((height, width), -np.inf, np.float32)
    sun = np.array([0.4, 0.85, 0.35]) / np.linalg.norm([0.4, 0.85, 0.35])
    textures = {}
    # the cutout: what stays still over the animated sea (under water only the shallows and the foam)
    below, over, over_alpha = None, None, None

    def mesh(part):
        name = part["textura"]
        if name not in textures:
            textures[name] = np.array(Image.open(os.path.join(folder, "texturas", name)).convert("RGBA"))
        texture = textures[name]
        sea = None
        tall, wide = texture.shape[:2]
        kind, start = part["tipo"], part["inicio"]
        for first in range(start, start + part["vertices"], 3):
            corners = vertices[first:first + 3]
            screen = project(corners[:, :3].astype(float))
            screen[:, :2] *= scale
            hit = raster(screen, width, height)
            if hit is None:
                continue
            rows, columns, inside, weights = hit
            near = sum(w * z for w, z in zip(weights, screen[:, 2]))
            seen = inside & (near > depth[rows, columns])
            if not seen.any():
                continue
            w = np.stack([weight[seen] for weight in weights], 1)
            uv = w @ corners[:, 3:5]
            solid = kind in ("objeto", "barco")
            if solid:
                uv = np.mod(uv, 1.0001)
                if not part.get("repeteV", True):
                    uv[:, 1] = (w @ corners[:, 4]).clip(0, 1)
            elif part.get("cor"):        # a sea picture of its own: it repeats without a seam
                uv = np.mod(uv, 1.0)
            else:                        # the ground mirrors its textures, which hides the seam
                uv = 1 - np.abs(np.mod(uv, 2) - 1)
            texels = texture[(uv[:, 1] * (tall - 1) + 0.5).astype(int).clip(0, tall - 1),
                             (uv[:, 0] * (wide - 1) + 0.5).astype(int).clip(0, wide - 1)]
            light = 0.72 + 0.38 * abs(float(corners[0, 5:8] @ sun))
            shaded = (texels[:, :3] * light).clip(0, 255)
            if "relevo" in scene:        # what is under the sea turns blue
                sunk = (-(w @ corners[:, 1]) / 16).clip(0, 1)[:, None]
                shaded = shaded * (1 - sunk) + np.array([26, 89, 115]) * sunk
            ys, xs = np.nonzero(seen)
            ys, xs = ys + rows.start, xs + columns.start
            if kind == "agua":           # the sea, see-through: paler over the shallows, with foam on the beach
                floor = w @ corners[:, 8]
                deep = (-floor / 12).clip(0, 1)[:, None]
                ripple = (texels[:, :3].mean(1) / 255 - 0.3)[:, None]
                water = np.array([0.25, 0.72, 0.74]) * (1 - deep) + np.array([0.07, 0.3, 0.5]) * deep + ripple * 0.55
                if part.get("cor"):  # the picture's own colors, turning turquoise over the shallows
                    water = texels[:, :3] / 255 * (0.9 - 0.1 * deep) + np.array([0.08, 0.3, 0.22]) * (1 - deep)
                wave = floor + 0.45 * np.sin(w @ corners[:, 0] * 0.07 + w @ corners[:, 2] * 0.05)
                t = ((wave + 1.5) / 1.1).clip(0, 1)
                foam = t * t * (3 - 2 * t) * (floor >= -4)
                ring = ((0.25 - np.abs(wave + 3)) / 0.25).clip(0, 1) * 0.45
                white = np.minimum(foam + ring, 1)[:, None]
                water = (water * (1 - white) + 0.97 * white).clip(0, 1) * 255
                alpha = np.maximum(0.38 + 0.55 * deep[:, 0], foam * 0.85)[:, None]
                if over is not None:
                    tint = below[ys, xs] * 0.45 + np.array([0.1, 0.55, 0.6]) * 255 * 0.55
                    shallow = 0.85 * (1 - deep)
                    froth = 0.85 * white
                    opacity = froth + shallow * (1 - froth)
                    over[ys, xs] = (247 * froth + tint * shallow * (1 - froth)) / np.maximum(opacity, 1e-6)
                    over_alpha[ys, xs] = opacity[:, 0]
                color[ys, xs] = water * alpha + color[ys, xs] * (1 - alpha)
            elif kind == "mancha":       # see-through patches over the grass: no depth
                alpha = (w @ corners[:, 8] * texels[:, 3] / 255)[:, None]
                color[ys, xs] = shaded * alpha + color[ys, xs] * (1 - alpha)
            else:
                keep = texels[:, 3] >= (128 if solid else 0)
                color[ys[keep], xs[keep]] = shaded[keep]
                depth[ys[keep], xs[keep]] = near[seen][keep]

    for kind in ("chao", "mancha"):
        for part in scene["malhas"]:
            if part["tipo"] == kind:
                mesh(part)

    # round soft shadows under the trees, on the ground
    for x, *up, z, radius in scene["sombras"]:
        center = project(np.array([[x, up[0] if up else 0, z]], float))[0] * scale
        rx, ry = radius * UNIT * scale, radius * UNIT * scale * math.sin(PITCH)
        left, right = max(int(center[0] - rx), 0), min(int(center[0] + rx) + 1, width)
        top, bottom = max(int(center[1] - ry), 0), min(int(center[1] + ry) + 1, height)
        if left >= right or top >= bottom:
            continue
        ys, xs = np.mgrid[top:bottom, left:right]
        away = np.hypot((xs - center[0]) / rx, (ys - center[1]) / ry)
        t = ((1 - away) / 0.75).clip(0, 1)
        dark = (0.42 * t * t * (3 - 2 * t))[..., None]
        color[top:bottom, left:right] = color[top:bottom, left:right] * (1 - dark) + np.array([0, 8, 0]) * dark

    for kind in ("objeto", "barco", "agua"):
        if kind == "agua" and layers is not None:
            below, over, over_alpha = color.copy(), color.copy(), np.isfinite(depth).astype(np.float32)
        for part in scene["malhas"]:
            if part["tipo"] == kind:
                mesh(part)
    if layers is not None:
        cutout = np.dstack([over, over_alpha * 255]).clip(0, 255).astype(np.uint8)
        layers["cutout"] = Image.fromarray(cutout, "RGBA").convert("RGBa").resize(
            (WIDTH * IMAGE_SCALE, HEIGHT * IMAGE_SCALE), Image.LANCZOS).convert("RGBA")
    return Image.fromarray(color.clip(0, 255).astype(np.uint8)).resize(
        (WIDTH * IMAGE_SCALE, HEIGHT * IMAGE_SCALE), Image.LANCZOS)


def ground_height(scene: dict, x: float, z: float) -> float:
    """The height of the ground, interpolated from `relevo`; 0 on a flat scenery"""
    if "relevo" not in scene:
        return 0.0
    start, step, heights = (scene["relevo"][key] for key in ("inicio", "passo", "alturas"))
    last = len(heights) - 1.001
    gx, gz = (min(last, max(0.0, (value - start) / step)) for value in (x, z))
    i, j = int(gx), int(gz)
    fx, fz = gx - i, gz - j
    north, south = heights[j], heights[j + 1]
    return (north[i] * (1 - fx) + north[i + 1] * fx) * (1 - fz) + (south[i] * (1 - fx) + south[i + 1] * fx) * fz


def under(scene: dict, x: float, y: float) -> tuple[float, float]:
    """The point of the ground (x, z) seen at a stage pixel"""
    east = (x - WIDTH / 2) / UNIT
    south = flat = (y - HEIGHT / 2) / UNIT / math.sin(PITCH) + SOUTH
    for _ in range(20):
        south = flat + ground_height(scene, east, south) / math.tan(PITCH)
    return east, south


def behind_buildings(scene: dict, vertices: np.ndarray) -> np.ndarray:
    """A mask of the stage where the buildings are drawn: walking there would be walking over their roofs"""
    mask = np.zeros((HEIGHT, WIDTH), bool)
    for part in scene["malhas"]:
        if part["tipo"] != "objeto" or not scene.get("blocos"):
            continue
        for first in range(part["inicio"], part["inicio"] + part["vertices"], 3):
            corners = vertices[first:first + 3, :3].astype(float)
            x, _, z = corners.mean(0)
            if not any(left <= x <= right and top <= z <= bottom for left, right, top, bottom in scene["blocos"]):
                continue
            hit = raster(project(corners), WIDTH, HEIGHT)
            if hit is not None:
                rows, columns, inside, _ = hit
                mask[rows, columns] |= inside
    return mask


def inside_area(x: float, z: float, corners: list) -> bool:
    """Whether the point is inside the polygon of (x, z) corners"""
    inside = False
    for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
        if (az > z) != (bz > z) and x < ax + (z - az) / (bz - az) * (bx - ax):
            inside = not inside
    return inside


def walkable_tiles(scene: dict, vertices: np.ndarray, spawn) -> list:
    """The tiles inside the playable area, on land, clear of trunks and buildings, connected to the spawn point"""
    limit = scene["limite"]
    island = "relevo" in scene
    hidden = behind_buildings(scene, vertices)
    free = {}
    for column in range(-50, 150):
        for row in range(-50, 150):
            x = ORIGIN_X + (column - row) * TILE_WIDTH / 2
            y = ORIGIN_Y + (column + row) * TILE_HEIGHT / 2
            if not (0 <= x < WIDTH and 0 <= y < HEIGHT) or hidden[int(y), int(x)]:
                continue
            east, south = under(scene, x, y)
            if abs(east) > limit or not -limit <= south <= limit - (0 if island else CANOPY):
                continue
            if island and ground_height(scene, east, south) <= 0.2:
                continue
            # a scenery with cliffs says where one walks: inside any of the `livre` polygons
            if "livre" in scene and (not any(inside_area(east, south, area) for area in scene["livre"])
                                     # on a cliff face the guess of the ground does not fall back on the pixel
                                     or abs(project(np.array([[east, ground_height(scene, east, south), south]]))[0][1] - y) > 6):
                continue
            if any(left - BODY <= east <= right + BODY and top - BODY <= south <= bottom + BODY
                   for left, right, top, bottom in scene.get("blocos", [])):
                continue
            if all(math.hypot(east - ox, south - oz) >= radius + BODY for ox, oz, radius in scene["obstaculos"]):
                free[column, row] = (x, y)
    start = min(free, key=lambda tile: math.dist(free[tile], spawn))
    reached, queue = {start}, [start]
    while queue:
        column, row = queue.pop()
        for step in ((column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1)):
            if step in free and step not in reached:
                reached.add(step)
                queue.append(step)
    print(f"tiles: {len(reached)} reachable of {len(free)}")
    return sorted(reached)


def main():
    global WIDTH, HEIGHT, ORIGIN_X, ORIGIN_Y, UNIT, SOUTH, CANOPY
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--image", required=True)
    parser.add_argument("--grid", required=True)
    parser.add_argument("--width", type=int, default=WIDTH, help="the stage's width (it is 4:3)")
    parser.add_argument("--unit", type=float, default=UNIT, help="stage pixels per scene unit")
    parser.add_argument("--south", type=float, default=SOUTH, help="the scene's z in the middle of the stage")
    parser.add_argument("--canopy", type=float, default=CANOPY,
                        help="flat sceneries: how much of the south edge is hidden under tall trees (0 = low border)")
    parser.add_argument("--cutout", help="also write the picture with the sea see-through (.webp), for an animated sea")
    parser.add_argument("--water", help="where to copy the scenery's animated sea (.webp); goes with --cutout")
    parser.add_argument("--spawn", default="0,0", help="x,z of the scene where the character arrives")
    args = parser.parse_args()
    WIDTH, HEIGHT, UNIT, SOUTH = args.width, args.width * 3 // 4, args.unit, args.south
    ORIGIN_X, ORIGIN_Y = WIDTH // 2, -WIDTH // 4
    CANOPY = args.canopy

    layers = {} if args.cutout else None
    draw(args.folder, layers=layers).save(args.image, quality=86)
    scene, vertices = load(args.folder)
    water = None
    if args.cutout:
        layers["cutout"].save(args.cutout, quality=86)
        shutil.copyfile(os.path.join(args.folder, scene["agua_animada"]["arquivo"]), args.water)
        water = {"over": "maps/" + os.path.basename(args.cutout), "animation": "maps/" + os.path.basename(args.water),
                 "tile": scene["agua_animada"]["lado"] * UNIT}   # stage pixels one repetition covers

    def pixel(x: float, z: float) -> tuple[int, int]:
        screen = project(np.array([[x, ground_height(scene, x, z), z]], float))[0]
        return round(float(screen[0])), round(float(screen[1]))

    spawn = pixel(*(float(value) for value in args.spawn.split(",")))
    with open(args.grid, "w", encoding="utf-8") as file:
        json.dump({"width": WIDTH, "height": HEIGHT, "origin_x": ORIGIN_X, "origin_y": ORIGIN_Y,
                   "spawn": spawn, **({"water": water} if water else {}),
                   "tiles": walkable_tiles(scene, vertices, spawn)}, file, separators=(",", ":"))
    if "barco" in scene:
        boat = pixel(scene["barco"]["centro"][0], scene["barco"]["centro"][2])
        print(f"boat at {boat[0] / WIDTH:.3f}, {boat[1] / HEIGHT:.3f} of the image")
    print(f"spawn at {spawn[0] / WIDTH:.3f}, {spawn[1] / HEIGHT:.3f}")


if __name__ == "__main__":
    main()
