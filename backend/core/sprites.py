"""Sprite sheet descriptions. The client animates from them (frame size, anchor, one clip per animation and facing).

Monsters:   assets/sprites/monsters/<name>/<name>.json
Characters: bodies and heads are separate sheets, one set per gender, and the client puts them together:
            assets/sprites/characters/<gender>/jobs/<any folder>/<job sheet>_<gender>.json
            assets/sprites/characters/<gender>/heads/<hair>_<gender>/<hair>_<gender>.json
Headgear that shows on the character: assets/sprites/characters/<gender>/headgear/<item id>_<gender>/<same>.json
Every sheet's image is <json name>_sheet.png beside its JSON.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
GENDERS = ("male", "female")


def character_dir(gender: str, kind: str) -> Path:
    """kind: "jobs" or "heads" """
    return SPRITES_DIR / "characters" / gender / kind


def find_sheet_file(name: str) -> Path | None:
    if not name or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        return None
    monster = SPRITES_DIR / "monsters" / name / f"{name}.json"
    if monster.is_file():
        return monster
    gender = name.rsplit("_", 1)[-1]
    if gender not in GENDERS:
        return None
    head = character_dir(gender, "heads") / name / f"{name}.json"
    if head.is_file():
        return head
    headgear = character_dir(gender, "headgear") / name / f"{name}.json"
    if headgear.is_file():
        return headgear
    return next(iter(sorted(character_dir(gender, "jobs").glob(f"*/{name}.json"))), None)


@lru_cache(maxsize=None)
def get_sheet(name: str) -> dict | None:
    """The sheet's JSON (src relative to assets/), or None when there is no such sheet."""
    path = find_sheet_file(name)
    if path is None:
        return None
    sheet = json.loads(path.read_text(encoding="utf-8"))
    # where the image really is, whatever the JSON says. The version makes a changed image a new address: browsers
    # keep the old one for days, and it would not match the new description (rows missing, a sprite that vanishes)
    image = path.with_name(f"{path.stem}_sheet.png")
    version = f"?v={int(image.stat().st_mtime)}" if image.is_file() else ""
    sheet["src"] = image.relative_to(ASSETS_DIR).as_posix() + version
    return sheet


def list_heads(gender: str) -> list[int]:
    """The hair numbers a player can choose (folders named <number>_<gender>)"""
    folder = character_dir(gender, "heads")
    if not folder.is_dir():
        return []
    return sorted(int(match.group(1)) for path in folder.iterdir()
                  if (match := re.fullmatch(rf"(\d+)_{gender}", path.name)) and (path / f"{path.name}.json").is_file())


def list_job_sheets() -> list[str]:
    """Body sheet names without the gender ("novice"), as a class stores them"""
    return sorted({path.stem[: -len(gender) - 1] for gender in GENDERS
                   for path in character_dir(gender, "jobs").glob(f"*/*_{gender}.json")})


def body_name(job_sheet: str, gender: str) -> str:
    return f"{job_sheet}_{gender}"


def head_name(hair: int, gender: str) -> str:
    return f"{hair}_{gender}"


def character_sheet(job_sheet: str, gender: str, hair: int, headgear: str | None = None) -> str:
    """What the client asks for: "<body>+<head>", two sheets it draws as one, plus "+<headgear>" when the equipped
    head item has a sprite"""
    name = f"{body_name(job_sheet, gender)}+{head_name(hair, gender)}"
    if headgear and find_sheet_file(f"{headgear}_{gender}"):
        name += f"+{headgear}_{gender}"
    return name


def sheets_for(names) -> dict:
    """The descriptions of the plain sheets among the names (a character's "body+head" is put together by the client)"""
    return {name: sheet for name in names if name and (sheet := get_sheet(name)) is not None}
