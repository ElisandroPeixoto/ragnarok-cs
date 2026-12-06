"""Hunts (docs/sistema-de-combate.md). The battle lives on the server (core/battle_engine.py): the client starts it,
sends the hero's actions and plays back the `events` each answer carries. The result is settled from what happened
in the battle, never from what the client reports."""
import random
from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_model import CharacterModel
from models.jobs_model import JobModel
from models.map_monster_model import MapMonsterModel
from models.maps_model import MapModel
from models.monsters_model import MonsterModel
from schemas.battle_schema import BattleSchemaCreate, BattleMove, BattleAttack
from schemas.character_schema import CharacterSchemaResponse
from core.deps import get_session
from core.battle_rules import MIN_MONSTERS, MAX_MONSTERS
from core.exp_rule import exp_gain
from core.settlement import settle_hunt
from core import battle_engine as engine
from core.sprites import sheets_for

router = APIRouter()


def skill_to_dict(skill) -> dict:
    return {"ap_cost": skill.ap_cost, "damage": skill.damage, "range": skill.range, "icon": skill.icon}


def hero_unit(character: CharacterModel, job: JobModel) -> dict:
    return {
        "name": character.name, "job": job.name, "team": "player", "level": character.level,
        "sheet": job.sheet, "avatar": job.avatar,
        "offset_x": job.offset_x, "offset_y": job.offset_y,
        "hp": character.hp, "max_hp": character.max_hp,
        "ap": job.max_ap, "max_ap": job.max_ap,
        "skills": [link.skill.name for link in job.skill_links],
    }


def monster_unit(monster: MonsterModel, hero_level: int) -> dict:
    return {
        "name": monster.name, "team": "enemy",
        "sheet": monster.sheet, "level": monster.level, "ai": monster.ai,
        "exp_reward": exp_gain(hero_level, monster.level, monster.base_exp),   # paid only if the hero wins the hunt
        "offset_x": monster.offset_x, "offset_y": monster.offset_y,
        "hp": monster.max_hp, "max_hp": monster.max_hp,
        "ap": monster.max_ap, "max_ap": monster.max_ap,
        "skills": [link.skill.name for link in monster.skill_links],
    }


def find_battle(battle_id: str) -> engine.Battle:
    try:
        return engine.get(battle_id)
    except engine.BattleError as error:
        raise HTTPException(status_code=error.status, detail=error.reason)


def reply(battle: engine.Battle, events: list[dict]) -> dict:
    return {"events": events, "state": engine.snapshot(battle)}


"""Start a hunt: the hero plus MIN_MONSTERS to MAX_MONSTERS monsters rolled from the map's monsters, weighted by each
monster's spawn_rate (repeats allowed). The hunt ends when the hero kills them all (victory) or dies (defeat)"""
@router.post("/", status_code=status.HTTP_201_CREATED)
async def start_battle(battle: BattleSchemaCreate, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, battle.character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    job = await db.get(JobModel, character.job)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{character.job}' not found")
    game_map = await db.get(MapModel, battle.map_id)
    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")
    if character.current_map_id != game_map.id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The character is not on that map")

    result = await db.execute(select(MapMonsterModel).where(MapMonsterModel.map_id == battle.map_id)
                              .order_by(MapMonsterModel.monster_id))
    spawns = [spawn for spawn in result.scalars().all() if spawn.spawn_rate > 0]
    if not spawns:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No monsters to hunt on this map")

    rolled = random.choices(spawns, weights=[spawn.spawn_rate for spawn in spawns],
                            k=random.randint(MIN_MONSTERS, MAX_MONSTERS))
    skills = {link.skill.name: skill_to_dict(link.skill)
              for owner in (job, *[spawn.monster for spawn in spawns]) for link in owner.skill_links}
    live = engine.new_battle(character.id, game_map.id, hero_unit(character, job), skills,
                             [monster_unit(spawn.monster, character.level) for spawn in rolled])
    live.background_image = game_map.background_image
    engine.register(live)
    sheets = sheets_for({unit["sheet"] for unit in live.units.values()})
    return {"events": [], "state": engine.snapshot(live, sheets)}


"""The battle as it is now (e.g. after a page reload)"""
@router.get("/{battle_id}")
async def get_battle(battle_id: str):
    battle = find_battle(battle_id)
    return engine.snapshot(battle, sheets_for({unit["sheet"] for unit in battle.units.values()}))


def hero_action(battle_id: str, action: str, **params) -> dict:
    battle = find_battle(battle_id)
    try:
        return reply(battle, engine.hero_action(battle, action, **params))
    except engine.BattleError as error:
        raise HTTPException(status_code=error.status, detail=error.reason)


"""The hero walks to a tile (1 AP per tile of the shortest path)"""
@router.post("/{battle_id}/move")
async def move(battle_id: str, body: BattleMove):
    return hero_action(battle_id, "move", col=body.col, row=body.row)


"""The hero uses a skill on a monster"""
@router.post("/{battle_id}/attack")
async def attack(battle_id: str, body: BattleAttack):
    return hero_action(battle_id, "attack", target_id=body.target_id, skill=body.skill)


"""Turn End: the monsters play (their events come back in order) and the hero's next turn starts"""
@router.post("/{battle_id}/end-turn")
async def end_turn(battle_id: str):
    battle = find_battle(battle_id)
    return reply(battle, engine.end_hero_turn(battle))


"""The client's turn clock reached zero: ends the turn if the server's clock agrees"""
@router.post("/{battle_id}/timeout")
async def timeout(battle_id: str):
    battle = find_battle(battle_id)
    try:
        return reply(battle, engine.timeout_hero_turn(battle))
    except engine.BattleError as error:
        raise HTTPException(status_code=error.status, detail=error.reason)


"""Settles a finished hunt (victory: every monster killed; defeat: the hero died): EXP, level, drops, penalty.
The EXP comes from the kills the battle recorded. Only once per battle"""
@router.post("/{battle_id}/finish")
async def finish(battle_id: str, db: AsyncSession = Depends(get_session)):
    battle = find_battle(battle_id)
    if battle.winner is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The battle is not over")
    if battle.settled:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The battle was already settled")
    character = await db.get(CharacterModel, battle.character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    battle.settled = True
    victory = battle.winner == "victory"
    outcome = await settle_hunt(db, character, victory, battle.kills if victory else [])
    report = engine.damage_report(battle)
    engine.BATTLES.pop(battle_id, None)
    return {
        "victory": victory,
        "damage_dealt": sum(entry["damage"] for entry in report),
        "monsters": report,
        "damage_taken": battle.damage_taken,
        "exp_gained": outcome["gained"],
        "exp_lost": outcome["lost"],
        "level_up": character.level if character.level > outcome["level_before"] else None,
        "drops": outcome["drops"],
        "drops_lost": outcome["drops_lost"],
        "character": CharacterSchemaResponse.model_validate(character),
    }


"""Leave: ends the hunt with no result (costs and pays nothing)"""
@router.delete("/{battle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def leave(battle_id: str):
    engine.BATTLES.pop(battle_id, None)
