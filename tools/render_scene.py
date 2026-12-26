"""Draws an exported 3D scenery (cena.json + cena.bin + texturas/) as one town map image, seen as the other maps are
(facing north, tilted down, without perspective), and lists the walkable tiles over it.

    python tools/render_scene.py <scene folder> --image assets/maps/<name>.jpg --grid backend/core/maps_data/<name>.json

The scene's axes: x to the east, y up, z to the south; the ground is y = 0 and `obstaculos` are the trunks.
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image

from render_ro_map import PITCH, TILE_HEIGHT, TILE_WIDTH, raster

WIDTH, HEIGHT = 1200, 900               # the walking stage
ORIGIN_X, ORIGIN_Y = WIDTH // 2, -WIDTH // 4
UNIT = 4.5                              # stage pixels per scene unit
IMAGE_SCALE, SAMPLING = 2, 3            # the image is this much larger than the stage, and is drawn larger still
BACKGROUND = (22, 34, 18)
CANOPY = 18                             # the southern strip hidden under the tree tops in front of it, in scene units
BODY = 2.0                              # how close to a trunk the character may stand, in scene units


def project(points: np.ndarray) -> np.ndarray:
    """scene (x, y, z) -> (stage x, stage y, nearness)"""
    x, up, south = points[:, 0], points[:, 1], points[:, 2]
    return np.stack([WIDTH / 2 + x * UNIT,
                     HEIGHT / 2 + (south * math.sin(PITCH) - up * math.cos(PITCH)) * UNIT,
                     up * math.sin(PITCH) + south * math.cos(PITCH)], 1)


def load(folder: str) -> tuple[dict, np.ndarray]:
    with open(os.path.join(folder, "cena.json"), encoding="utf-8") as file:
        scene = json.load(file)
    return scene, np.fromfile(os.path.join(folder, "cena.bin"), "<f4").reshape(-1, 9)   # position, uv, normal, alpha


def draw(folder: str, scene: dict | None = None, vertices: np.ndarray | None = None) -> Image.Image:
    """The scenery as a picture; `scene` and `vertices` replace the folder's own (the textures stay)"""
    if scene is None:
        scene, vertices = load(folder)
    scale = SAMPLING                      # stage pixels drawn per stage pixel (1.5x the final image)
    width, height = WIDTH * scale, HEIGHT * scale
    color = np.empty((height, width, 3), np.float32)
    color[:] = BACKGROUND
    depth = np.full((height, width), -np.inf, np.float32)
    sun = np.array([0.4, 0.85, 0.35]) / np.linalg.norm([0.4, 0.85, 0.35])
    textures = {}

    def mesh(part):
        name = part["textura"]
        if name not in textures:
            textures[name] = np.array(Image.open(os.path.join(folder, "texturas", name)).convert("RGBA"))
        texture = textures[name]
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
            if kind == "objeto":
                uv = np.mod(uv, 1.0001)
                if not part["repeteV"]:
                    uv[:, 1] = (w @ corners[:, 4]).clip(0, 1)
            else:                        # the ground mirrors its textures, which hides the seam
                uv = 1 - np.abs(np.mod(uv, 2) - 1)
            texels = texture[(uv[:, 1] * (tall - 1) + 0.5).astype(int).clip(0, tall - 1),
                             (uv[:, 0] * (wide - 1) + 0.5).astype(int).clip(0, wide - 1)]
            light = 0.72 + 0.38 * abs(float(corners[0, 5:8] @ sun))
            shaded = (texels[:, :3] * light).clip(0, 255)
            ys, xs = np.nonzero(seen)
            ys, xs = ys + rows.start, xs + columns.start
            if kind == "mancha":         # see-through patches over the grass: no depth
                alpha = (w @ corners[:, 8] * texels[:, 3] / 255)[:, None]
                color[ys, xs] = shaded * alpha + color[ys, xs] * (1 - alpha)
            else:
                keep = texels[:, 3] >= (128 if kind == "objeto" else 0)
                color[ys[keep], xs[keep]] = shaded[keep]
                depth[ys[keep], xs[keep]] = near[seen][keep]

    for kind in ("chao", "mancha"):
        for part in scene["malhas"]:
            if part["tipo"] == kind:
                mesh(part)

    # round soft shadows under the trees, on the ground
    for x, z, radius in scene["sombras"]:
        center = project(np.array([[x, 0, z]], float))[0] * scale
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

    for part in scene["malhas"]:
        if part["tipo"] == "objeto":
            mesh(part)
    return Image.fromarray(color.clip(0, 255).astype(np.uint8)).resize(
        (WIDTH * IMAGE_SCALE, HEIGHT * IMAGE_SCALE), Image.LANCZOS)


def walkable_tiles(scene: dict, spawn) -> list:
    """The tiles inside the playable area and clear of the trunks, connected to the spawn point"""
    limit = scene["limite"]
    free = {}
    for column in range(-30, 110):
        for row in range(-30, 110):
            x = ORIGIN_X + (column - row) * TILE_WIDTH / 2
            y = ORIGIN_Y + (column + row) * TILE_HEIGHT / 2
            east, south = (x - WIDTH / 2) / UNIT, (y - HEIGHT / 2) / UNIT / math.sin(PITCH)
            if (abs(east) <= limit and -limit <= south <= limit - CANOPY
                    and all(math.hypot(east - ox, south - oz) >= radius + BODY for ox, oz, radius in scene["obstaculos"])):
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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--image", required=True)
    parser.add_argument("--grid", required=True)
    args = parser.parse_args()

    draw(args.folder).save(args.image, quality=86)
    with open(os.path.join(args.folder, "cena.json"), encoding="utf-8") as file:
        scene = json.load(file)
    spawn = (WIDTH // 2, HEIGHT // 2)
    with open(args.grid, "w", encoding="utf-8") as file:
        json.dump({"width": WIDTH, "height": HEIGHT, "origin_x": ORIGIN_X, "origin_y": ORIGIN_Y,
                   "spawn": spawn, "tiles": walkable_tiles(scene, spawn)}, file, separators=(",", ":"))


if __name__ == "__main__":
    main()
