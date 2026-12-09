"""Sitting down and recovering HP (docs/personagens.md).

While a character sits, HP comes back by REGEN_HP every REGEN_SECONDS. Nothing runs in the background: the character
keeps the HP it had when it sat (`hp`) and the moment (`sitting_since`), and the current HP is worked out from those
whenever it is read. It is only written down when the character stands up.
"""
import time

REGEN_HP = 5
REGEN_SECONDS = 2


def rested_hp(hp: int, max_hp: int, sitting_since: float | None, now: float | None = None) -> int:
    if sitting_since is None:
        return hp
    ticks = int(max(0.0, (time.time() if now is None else now) - sitting_since) // REGEN_SECONDS)
    return min(max_hp, hp + ticks * REGEN_HP)


def sit_down(character) -> None:
    if character.sitting_since is None:
        character.sitting_since = time.time()


def stand_up(character) -> None:
    """Keeps what was recovered. Safe to call on someone already standing."""
    if character.sitting_since is not None:
        character.hp = rested_hp(character.hp, character.max_hp, character.sitting_since)
        character.sitting_since = None
