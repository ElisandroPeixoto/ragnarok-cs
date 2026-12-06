"""Sprite sheet descriptions (assets/sprites/<group>/<name>/<name>.json, made by tools/ro_to_sheet.py).
The client animates from them (frame size, anchor, one clip per animation and facing)."""
import json
from functools import lru_cache
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"
SHEET_GROUPS = ("characters", "monsters")   # assets/sprites/<group>/<name>/


def find_sheet_file(name: str) -> Path | None:
    if not name or any(char in name for char in ("/", "\\", ".")) or name != name.strip():
        return None
    return next((path for group in SHEET_GROUPS
                 if (path := ASSETS_DIR / "sprites" / group / name / f"{name}.json").is_file()), None)


@lru_cache(maxsize=None)
def get_sheet(name: str) -> dict | None:
    """The sheet's JSON (src relative to assets/), or None when there is no such sheet."""
    path = find_sheet_file(name)
    return json.loads(path.read_text(encoding="utf-8")) if path else None


def clear_cache() -> None:
    """The management panel uploads new sheets: forget what was read."""
    get_sheet.cache_clear()


def sheets_for(names) -> dict:
    return {name: sheet for name in names if name and (sheet := get_sheet(name)) is not None}
