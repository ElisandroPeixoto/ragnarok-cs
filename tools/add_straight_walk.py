"""Adds the straight walks (walk_n, walk_s, walk_e, walk_w on screen) to every class's body sheets and every head sheet.

The sheets already have the four diagonal walks; this appends one row per new direction and leaves the other frames
untouched. It reads the RO files from <source>/jobs/<gender>/ and <source>/heads/<gender>/. Sheets that already have
the clips are skipped, so run it again after adding a class or a head.

    python tools/add_straight_walk.py "C:/Users/<you>/Documents/Sprites Ragnarok"
"""
import json
import sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import ro_to_sheet as r

SRC = Path(sys.argv[1])
SOURCE_NAMES = {"taekwon_kid": "taekwon"}  # classes whose RO file has another name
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
    # heads are hung on the Novice's neck; each body's `head_offset` says how far its own neck is from that one
    novice = r.Part(str(SRC / "jobs" / gender / f"novice_{gender}"))
    sheets = []
    for path in sorted((OUT / gender / "jobs").glob("*/*.json")):
        job = path.stem.removesuffix(f"_{gender}")
        sheets.append((path, str(SRC / "jobs" / gender / f"{SOURCE_NAMES.get(job, job)}_{gender}"), None))
    for folder in sorted((OUT / gender / "heads").iterdir()):
        sheets.append((folder / f"{folder.name}.json", str(SRC / "heads" / gender / folder.name), novice))
    for path, source, hang in sheets:
        meta = json.loads(path.read_text(encoding="utf-8"))
        if "walk_s" in meta["clips"]:
            continue
        png = path.with_name(path.stem + "_sheet.png")
        old = Image.open(png).convert("RGBA")
        w, h, ax, ay = meta["frame_w"], meta["frame_h"], meta["anchor_x"], meta["anchor_y"]
        count = meta["clips"]["walk_se"]["frames"]
        part = r.Part(source)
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
            if hang is None:
                offsets = []
                for motion in range(count):
                    mine = r.first_anchor(r.motion_of(part, WALK * 8 + NEW[name], motion))
                    base = r.first_anchor(r.motion_of(novice, WALK * 8 + NEW[name], motion))
                    offsets.append([mine[0] - base[0], mine[1] - base[1]])
                clip["head_offset"] = offsets
            meta["clips"][f"walk_{name}"] = clip
            meta["rows"] += 1
        meta.update(frame_w=new_w, frame_h=new_h, anchor_x=left, anchor_y=top)
        sheet.save(png, optimize=True)
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"{path.stem}: {w}x{h} -> {new_w}x{new_h}")
