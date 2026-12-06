"""Save the selected character during the app session.

Flet web runs every browser tab inside one Python process, so the state is kept per page (one page = one player);
the desktop app has a single page and behaves as before. Outside any page (no Flet context) a shared store is used.
"""
import weakref
import flet as ft

_shared: dict = {}
_by_page: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()


def _store() -> dict:
    try:
        page = ft.context.page
    except Exception:   # no page in this context
        return _shared
    if page is None:
        return _shared
    try:
        return _by_page.setdefault(page, {})
    except TypeError:   # page not weak-referenceable / hashable
        return _shared


def set_current_character(character: dict) -> None:
    _store()["character"] = character


def get_current_character() -> dict | None:
    return _store().get("character")


def set_battle_return_route(route: str) -> None:
    _store()["return_route"] = route


def get_battle_return_route() -> str | None:
    return _store().get("return_route")


def set_battle_setup(setup: dict) -> None:
    _store()["setup"] = setup


def get_battle_setup() -> dict | None:
    return _store().get("setup")


def set_battle_result(result: dict) -> None:
    """What the map screen shows in the pop up after a battle (see components/battle_result_dialog.py)"""
    _store()["result"] = result


def pop_battle_result() -> dict | None:
    """Returns the pending battle result and forgets it, so the pop up shows only once"""
    return _store().pop("result", None)
