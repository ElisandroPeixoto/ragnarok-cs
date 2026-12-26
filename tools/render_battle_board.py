"""Draws the battle board's background from the Training Clearing's scenery: its grass, with a few of its trees
placed around the grid (the board itself stays open).

    python tools/render_battle_board.py <scene folder> --image assets/battle_boards/<name>.jpg
"""
import argparse
import math

import numpy as np

import render_scene as scenery

# the board of backend/core/battle_engine.py (BOARD): its size and the corners of the tile grid
WIDTH, HEIGHT = 1100, 700
GRID_CENTER, GRID_HALF = (580, 356), (480, 240)
UNIT = 7.0                              # pixels per scene unit: trees in proportion to the units

# (kind of tree, x, y of its foot in the board's pixels, size)
TREES = [
    ("leafy", 75, 150, 1.0), ("leafy", 215, 85, 0.85), ("stump", 340, 70, 0.9),
    ("leafy", 880, 80, 0.8), ("leafy", 1025, 170, 1.0),
    ("leafy", 75, 655, 0.95), ("stump", 225, 640, 0.8),
    ("leafy", 1030, 650, 1.0), ("stump", 900, 660, 0.7),
]
LEAFY, STUMP = ("arvore_01", "arvore_02"), ("tronco_seco",)
UNDERGROWTH = ("flor", "moita")


def ground_point(x: float, y: float) -> np.ndarray:
    """board pixel -> scene (x, 0, z)"""
    return np.array([(x - WIDTH / 2) / UNIT, 0, (y - HEIGHT / 2) / UNIT / math.sin(scenery.PITCH)])


def models(scene: dict, vertices: np.ndarray) -> dict:
    """One tree of each kind, cut from those standing alone inside the clearing: {kind: [(texture, triangles)]},
    with the foot of the trunk at the origin."""
    trunks = [(x, z) for x, z, _ in scene["obstaculos"] if max(abs(x), abs(z)) <= 75]
    found = {}
    for kind, names in (("leafy", LEAFY), ("stump", STUMP)):
        for x, z in trunks:
            parts = []
            for part in scene["malhas"]:
                if not part["textura"].startswith(names):
                    continue
                triangles = vertices[part["inicio"]:part["inicio"] + part["vertices"]].reshape(-1, 3, 9)
                middle = triangles[:, :, :3].mean(1)
                near = np.hypot(middle[:, 0] - x, middle[:, 2] - z) < 13
                if near.any():
                    tree = triangles[near].copy()
                    tree[:, :, 0] -= x
                    tree[:, :, 2] -= z
                    parts.append((part, tree))
            if parts:
                found[kind] = parts
                break
    return found


def compose(scene: dict, vertices: np.ndarray) -> tuple[dict, np.ndarray]:
    meshes, chunks, shadows = [], [], []
    total = 0

    def add(part, triangles):
        nonlocal total
        data = triangles.reshape(-1, 9)
        meshes.append({**part, "inicio": total, "vertices": len(data)})
        chunks.append(data)
        total += len(data)

    for part in scene["malhas"]:
        triangles = vertices[part["inicio"]:part["inicio"] + part["vertices"]].reshape(-1, 3, 9)
        if part["tipo"] != "objeto":
            add(part, triangles)
        elif part["textura"].startswith(UNDERGROWTH):   # flowers and bushes, only outside the grid
            screen = scenery.project(triangles.reshape(-1, 9)[:, :3].astype(float)).reshape(-1, 3, 3).mean(1)
            away = (np.abs(screen[:, 0] - GRID_CENTER[0]) / GRID_HALF[0]
                    + np.abs(screen[:, 1] - GRID_CENTER[1]) / GRID_HALF[1])
            add(part, triangles[away > 1.12])

    trees = models(scene, vertices)
    for index, (kind, x, y, size) in enumerate(TREES):
        foot = ground_point(x, y)
        angle = index * 2.4                              # each one turned its own way
        cos, sin = math.cos(angle), math.sin(angle)
        widest = 0.0
        for part, tree in trees[kind]:
            copy = tree.copy()
            east, south = tree[:, :, 0].copy(), tree[:, :, 2].copy()
            copy[:, :, 0] = foot[0] + size * (cos * east + sin * south)
            copy[:, :, 1] = tree[:, :, 1] * size
            copy[:, :, 2] = foot[2] + size * (cos * south - sin * east)
            add(part, copy)
            widest = max(widest, float(np.hypot(east, south).max()) * size)
        shadows.append([float(foot[0]), float(foot[2]), widest * 0.85])

    return {**scene, "malhas": meshes, "sombras": shadows}, np.concatenate(chunks).astype(np.float32)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--image", required=True)
    args = parser.parse_args()

    scenery.WIDTH, scenery.HEIGHT, scenery.UNIT = WIDTH, HEIGHT, UNIT
    scene, vertices = compose(*scenery.load(args.folder))
    scenery.draw(args.folder, scene, vertices).save(args.image, quality=88)


if __name__ == "__main__":
    main()
