"""Adds the straight walks (walk_n, walk_s, walk_e, walk_w on screen) to a class's body sheets and to every head sheet.

The sheets already have the four diagonal walks; this appends one row per new direction and leaves the other rows
untouched. It reads the RO files from <source>/jobs/<gender>/ and <source>/heads/<gender>/. Running it again is safe:
sheets that already have the clips are skipped.

    python tools/add_straight_walk.py "D:/Sprites Ragnarok" novice
"""
import json
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import ro_to_sheet as r

SRC, JOB = Path(sys.argv[1]), sys.argv[2]
OUT = Path("assets/sprites/characters")
NEW = {"s": 0, "w": 2, "n": 4, "e": 6}
WALK = 1

def frames_of(part, body, action, count):
    """Per motion, the layers around the body's origin; `body` given: the part is a head hung on its anchor."""
    out = []
    for m in range(count):
        mine = r.motion_of(part, action, m)
        dx = dy = 0
        if body:
            a, b = r.first_anchor(r.motion_of(body, action, m)), r.first_anchor(mine)
            dx, dy = a[0] - b[0], a[1] - b[1]
        out.append([(img, x + dx, y + dy) for img, x, y in filter(None, (r.place(l, part.frames) for l in mine["layers"]))])
    return out

def paint(layers, w, h, ax, ay):
    canvas = Image.new("RGBA", (w, h))
    for img, x, y in layers:
        canvas.alpha_composite(img, (ax + x, ay + y))
    return canvas

for gender in ("male", "female"):
    body_path = next((OUT / gender / "jobs").glob(f"*/{JOB}_{gender}.json"))
    body = r.Part(str(SRC / "jobs" / gender / f"{JOB}_{gender}"))
    sheets = [(body_path, body, None)]
    for folder in sorted((OUT / gender / "heads").iterdir()):
        sheets.append((folder / f"{folder.name}.json", r.Part(str(SRC / "heads" / gender / folder.name)), body))
    for path, part, hang in sheets:
        meta = json.loads(path.read_text(encoding="utf-8"))
        if "walk_s" in meta["clips"]:
            continue
        png = path.with_name(path.stem + "_sheet.png")
        old = Image.open(png).convert("RGBA")
        w, h, ax, ay = meta["frame_w"], meta["frame_h"], meta["anchor_x"], meta["anchor_y"]
        count = meta["clips"]["walk_se"]["frames"]
        rows = {name: frames_of(part, hang, WALK * 8 + d, count) for name, d in NEW.items()}
        # the new frames may reach further from the feet than the old ones: then every frame grows around the anchor
        items = [item for row in rows.values() for layers in row for item in layers]
        left = max(ax, -min(x for _, x, _ in items))
        top = max(ay, -min(y for _, _, y in items))
        new_w = left + max(w - ax, max(x + img.width for img, x, _ in items))
        new_h = top + max(h - ay, max(y + img.height for img, _, y in items))
        sheet = Image.new("RGBA", (new_w * meta["cols"], new_h * (meta["rows"] + len(rows))))
        for row in range(meta["rows"]):
            for col in range(meta["cols"]):
                frame = old.crop((col * w, row * h, (col + 1) * w, (row + 1) * h))
                sheet.paste(frame, (col * new_w + left - ax, row * new_h + top - ay))
        for clip in meta["clips"].values():
            if "box" in clip:
                clip["box"] = [clip["box"][0] + left - ax, clip["box"][1] + top - ay, *clip["box"][2:]]
        for name, frames in rows.items():
            row = meta["rows"]
            painted = [paint(layers, new_w, new_h, left, top) for layers in frames]
            for col, frame in enumerate(painted):
                sheet.paste(frame, (col * new_w, row * new_h))
            boxes = [frame.getbbox() for frame in painted if frame.getbbox()]
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            clip = {**meta["clips"]["walk_se"], "row": row, "box": [x0, y0, max(b[2] for b in boxes) - x0,
                                                                   max(b[3] for b in boxes) - y0]}
            if "head_offset" in clip:
                clip["head_offset"] = [[0, 0]] * count
            meta["clips"][f"walk_{name}"] = clip
            meta["rows"] += 1
        meta.update(frame_w=new_w, frame_h=new_h, anchor_x=left, anchor_y=top)
        sheet.save(png, optimize=True)
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"{path.stem}: {w}x{h} -> {new_w}x{new_h}")
