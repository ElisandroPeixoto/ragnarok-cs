"""The history of each character's last hunts (docs/historico-de-batalhas.md): one record per finished or abandoned
hunt, with the numbers and the battle's log. Only the newest RECORDS_KEPT are kept."""
import time
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.battle_record_model import BattleRecordModel
from models.maps_model import MapModel
from core import battle_engine as engine

RECORDS_KEPT = 10


def attack_stats(log: list[dict], hero_names: set[str]) -> dict:
    """How many attacks each side made, and how they went (the log's "attack" entries)"""
    stats = {"hero_hits": 0, "hero_misses": 0, "hero_criticals": 0,
             "monster_hits": 0, "monster_misses": 0, "monster_criticals": 0}
    for entry in log:
        if entry["kind"] != "attack":
            continue
        side = "hero" if entry.get("actor") in hero_names else "monster"
        if entry.get("miss"):
            stats[f"{side}_misses"] += 1
        else:
            stats[f"{side}_hits"] += 1
            if entry.get("critical"):
                stats[f"{side}_criticals"] += 1
    return stats


async def record_battle(db: AsyncSession, battle: engine.Battle, outcome: str, exp_gained: int = 0,
                        exp_lost: int = 0, level_up: int | None = None, drops: list | None = None) -> None:
    """Saves the hunt and drops the character's records beyond the newest RECORDS_KEPT. `outcome` is
    "victory", "defeat" or "left" (Leave: no result)."""
    hero = battle.units["hero"]
    report = engine.damage_report(battle)   # same order as battle.monster_damage (spawn order)
    monsters = [{"name": entry["name"], "damage": entry["damage"],
                 # the dead leave battle.units when the next round starts
                 "killed": unit_id not in battle.units or battle.units[unit_id]["hp"] <= 0}
                for entry, unit_id in zip(report, battle.monster_damage)]
    game_map = await db.get(MapModel, battle.map_id)
    db.add(BattleRecordModel(
        character_id=battle.character_id, created_at=time.time(), map_id=battle.map_id,
        map_name=game_map.name if game_map else battle.map_id, outcome=outcome, rounds=battle.round,
        duration=int(time.monotonic() - battle.created), damage_dealt=sum(m["damage"] for m in monsters),
        damage_taken=battle.damage_taken, exp_gained=exp_gained, exp_lost=exp_lost, level_up=level_up,
        hp_start=hero["hp_start"], hp_end=hero["hp"],   # the leader's; the damage numbers are the whole party's
        monsters=monsters,
        drops=[{"name": d["name"], "icon": d["icon"], "amount": d["amount"]} for d in (drops or [])],
        stats=attack_stats(battle.log, {unit["name"] for unit in battle.heroes()}), log=list(battle.log),
    ))
    await db.flush()
    keep = (await db.execute(select(BattleRecordModel.id).where(BattleRecordModel.character_id == battle.character_id)
                             .order_by(BattleRecordModel.id.desc()).limit(RECORDS_KEPT))).scalars().all()
    await db.execute(delete(BattleRecordModel).where(BattleRecordModel.character_id == battle.character_id,
                                                     BattleRecordModel.id.not_in(keep)))
    await db.commit()
