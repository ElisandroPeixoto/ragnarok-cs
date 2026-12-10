"""Sitting down and recovering HP (docs/personagens.md).

While a character sits, its HP Regen comes back every REGEN_SECONDS. Nothing runs in the background: the character
keeps the HP it had when it sat (`hp`) and the moment (`sitting_since`), and the current HP is worked out from those
whenever it is read. It is only written down when the character stands up.
"""
import time

REGEN_SECONDS = 5   # how much HP each tick gives is the character's HP Regen (core/attributes.py, base 2)


def rested_hp(hp: int, max_hp: int, sitting_since: float | None, regen: int,
              now: float | None = None) -> int:
    if sitting_since is None:
        return hp
    ticks = int(max(0.0, (time.time() if now is None else now) - sitting_since) // REGEN_SECONDS)
    return min(max_hp, hp + ticks * regen)


def sit_down(character) -> None:
    if character.sitting_since is None:
        character.sitting_since = time.time()


def stand_up(character) -> None:
    """Keeps what was recovered. Safe to call on someone already standing."""
    if character.sitting_since is not None:
        character.hp = rested_hp(character.hp, character.max_hp, character.sitting_since,
                                 character.stats["hp_regen"])
        character.sitting_since = None
