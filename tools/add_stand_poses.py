"""Adds the standing poses of the other directions (stand_se, stand_sw, stand_nw, stand_ne, stand_w, stand_n, stand_e;
stand_s is already there) to every class's body sheets, every head sheet and every headgear sheet, so a character
stops facing the way it walked.

It appends one row of one frame per direction and leaves the other frames untouched. It reads the RO files from
<source>/jobs/<gender>/, <source>/heads/<gender>/ and <source>/headgear/<item>/<gender>/. Sheets that already have the
clips are skipped, so run it again after adding a class, a head or a headgear.

    python tools/add_stand_poses.py "C:/Users/<you>/Documents/Sprites Ragnarok"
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
NEW = {"sw": 1, "w": 2, "nw": 3, "n": 4, "ne": 5, "e": 6, "se": 7}   # RO's direction numbers
STAND = 0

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
    # heads and headgear are hung on the Novice's neck; a body's `head_offset` says how far its own neck is from it
    novice = r.Part(str(SRC / "jobs" / gender / f"novice_{gender}"))
    sheets = []
    for path in sorted((OUT / gender / "jobs").glob("*/*.json")):
        job = path.stem.removesuffix(f"_{gender}")
        sheets.append((path, str(SRC / "jobs" / gender / f"{SOURCE_NAMES.get(job, job)}_{gender}"), None))
    for folder in sorted((OUT / gender / "heads").iterdir()):
        sheets.append((folder / f"{folder.name}.json", str(SRC / "heads" / gender / folder.name), novice))
    for folder in sorted((OUT / gender / "headgear").glob("*")):
        item = folder.name.removesuffix(f"_{gender}")
        sheets.append((folder / f"{folder.name}.json", str(SRC / "headgear" / item / gender / folder.name), novice))
    for path, source, hang in sheets:
        meta = json.loads(path.read_text(encoding="utf-8"))
        if "stand_se" in meta["clips"]:
            continue
        png = path.with_name(path.stem + "_sheet.png")
        old = Image.open(png).convert("RGBA")
        w, h, ax, ay = meta["frame_w"], meta["frame_h"], meta["anchor_x"], meta["anchor_y"]
        part = r.Part(source)
        rows = {name: frames_of(part, hang, STAND * 8 + d, 1) for name, d in NEW.items()}
        # the new frames may reach further from the feet than the old ones: then every frame grows around the anchor
        items = [item for row in rows.values() for layers in row for item in layers]
        left = max([ax] + [-x for _, x, _ in items])
        top = max([ay] + [-y for _, _, y in items])
        new_w = left + max([w - ax] + [x + img.width for img, x, _ in items])
        new_h = top + max([h - ay] + [y + img.height for img, _, y in items])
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
            frame = paint(frames[0], new_w, new_h, left, top)
            sheet.paste(frame, (0, row * new_h))
            x0, y0, x1, y1 = frame.getbbox() or (0, 0, 1, 1)
            clip = {**meta["clips"]["stand_s"], "row": row, "frames": 1, "box": [x0, y0, x1 - x0, y1 - y0]}
            clip.pop("head_offset", None)
            if hang is None:
                mine = r.first_anchor(r.motion_of(part, STAND * 8 + NEW[name], 0))
                base = r.first_anchor(r.motion_of(novice, STAND * 8 + NEW[name], 0))
                clip["head_offset"] = [[mine[0] - base[0], mine[1] - base[1]]]
            meta["clips"][f"stand_{name}"] = clip
            meta["rows"] += 1
        meta.update(frame_w=new_w, frame_h=new_h, anchor_x=left, anchor_y=top)
        sheet.save(png, optimize=True)
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(f"{path.stem}: {w}x{h} -> {new_w}x{new_h}")
