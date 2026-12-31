"""Hunts (docs/sistema-de-combate.md). The battle lives on the server (core/battle_engine.py): the client starts it,
sends the hero's actions and plays back the `events` each answer carries. The result is settled from what happened
in the battle, never from what the client reports."""
from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_model import CharacterModel
from models.jobs_model import JobModel
from models.map_monster_model import MapMonsterModel
from models.maps_model import MapModel
from models.monsters_model import MonsterModel
from models.monster_drop_model import MonsterDropModel
from models.items_model import ItemModel
from schemas.battle_schema import BattleSchemaCreate, BattleMove, BattleAttack
from schemas.character_schema import CharacterSchemaResponse
from core.deps import get_session
from core.attributes import MIN_ATTRIBUTE, MONSTER_STATS
from core import spots
from core.exp_rule import exp_gain
from core.settlement import settle_hunt
from core import battle_engine as engine
from core.sprites import sheets_for
from core.rest import stand_up
from core.battle_history import record_battle
from core.starter import has_weapon
from core import skills as skill_rules
from core.party import companions, can_fight
from core.inventory_rules import is_usable_weapon

router = APIRouter()


def skill_to_dict(skill) -> dict:
    return {"ap_cost": skill.ap_cost, "damage": skill.damage, "range": skill.range, "icon": skill.icon,
            "target": skill.target, "uses_bonus_ap": skill.name in skill_rules.BONUS_AP_SKILLS}


def hero_skill(skill, level: int) -> dict:
    """A skill as the hero uses it, at the level learned"""
    return {**skill_to_dict(skill), "damage": skill_rules.damage_at(skill.damage, level),
            "bonus": skill_rules.bonus_at(skill.name, level), "level": level}


def combat_values(stats: dict, luk: int) -> dict:
    """What the engine needs to resolve attacks and turns"""
    keys = ("attack", "magic_attack", "defense", "magic_defense", "hit", "flee", "aspd", "critical")
    return {**{key: stats[key] for key in keys}, "luk": luk}


def hero_unit(character: CharacterModel, job: JobModel) -> dict:
    learned = character.learned_skills
    # the type of the weapon in hand ("dagger"): the client picks the attack and hit sounds by it
    weapon = next((entry.item.type.lower() for entry in sorted(character.carried, key=lambda e: e.slot, reverse=True)
                   if is_usable_weapon(entry.slot, entry.item.type, entry.item.job, character.job)), None)
    skill_data = {link.skill.name: hero_skill(link.skill, learned[link.skill.name]) for link in job.skill_links
                  if link.skill.name in learned}
    if weapon == "bow":   # arrows fly any way, and farther with Vulture's Eye
        skill_data.update({link.skill.name: skill_to_dict(link.skill) for link in job.skill_links
                           if link.skill.name in skill_rules.INNATE})   # the Basic Attack shoots too
        eye = learned.get("Vulture's Eye")
        reach = skill_rules.BOW_RANGE + (skill_rules.bonus_at("Vulture's Eye", eye) if eye else 0)
        for name in skill_rules.BOW_SKILLS:
            if name in skill_data:
                skill_data[name].update(range=reach, ranged=True)
    return {
        **combat_values(character.stats, character.attributes["luk"]),
        "character_id": character.id,
        # this hero's skills at the levels learned (two of a class can differ)
        "skill_data": skill_data,
        "name": character.name, "job": job.name, "team": "player", "level": character.level,
        "sheet": character.sheet, "head": character.head,
        "weapon": weapon,
        "double_attack": skill_rules.bonus_at("Double Attack", learned["Double Attack"])
                         if "Double Attack" in learned else 0,
        "offset_x": job.offset_x, "offset_y": job.offset_y,
        "hp": character.hp_now, "max_hp": character.max_hp,
        "ap": character.base_ap, "max_ap": character.base_ap,
        "max_mp": job.max_mp,
        "skills": [link.skill.name for link in job.skill_links if link.skill.target != "passive"
                   and (link.skill.name in skill_rules.INNATE or link.skill.name in learned)],
    }


def monster_unit(monster: MonsterModel, hero_level: int, loot: list[dict]) -> dict:
    # a monster's combat values are its own (panel / seed); it has no attributes, so its LUK is the minimum
    return {
        **combat_values({stat: getattr(monster, stat) for stat in MONSTER_STATS}, MIN_ATTRIBUTE),
        "name": monster.name, "team": "enemy",
        "sheet": monster.sheet, "level": monster.level, "ai": monster.ai,
        "exp_reward": exp_gain(hero_level, monster.level, monster.base_exp),   # paid only if the hero wins the hunt
        "offset_x": monster.offset_x, "offset_y": monster.offset_y,
        "hp": monster.max_hp, "max_hp": monster.max_hp,
        "ap": monster.max_ap, "max_ap": monster.max_ap,
        "max_mp": monster.max_mp,
        "skills": [link.skill.name for link in monster.skill_links],
        "loot": loot,   # what Steal can take (cards cannot be stolen)
    }


def find_battle(battle_id: str) -> engine.Battle:
    try:
        return engine.get(battle_id)
    except engine.BattleError as error:
        raise HTTPException(status_code=error.status, detail=error.reason)


def reply(battle: engine.Battle, events: list[dict]) -> dict:
    return {"events": events, "state": engine.snapshot(battle)}


"""Start a hunt against one of the map's groups of monsters (GET /maps/{id}/spots). The hunt ends when the party kills
them all (victory) or falls (defeat)"""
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

    result = await db.execute(select(MapMonsterModel).where(MapMonsterModel.map_id == battle.map_id))
    monsters = {spawn.monster_id: spawn.monster for spawn in result.scalars().all()}
    spot = spots.find(battle.map_id, battle.spot_id)
    if spot is None or not monsters.keys() >= set(spot.monsters + spot.extras):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Those monsters are gone")

    if not await has_weapon(db, character):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Equip a weapon first")

    stand_up(character)   # hunting ends the rest
    if character.hp <= 0:
        await db.commit()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No HP left: sit down to recover first")

    # the companions that can fight join wherever they are; each one brings one more of the group's monsters
    party = [character]
    for member in await companions(db, character):
        if can_fight(member):
            stand_up(member)
            party.append(member)
    jobs = [job, *[await db.get(JobModel, member.job) for member in party[1:]]]
    hunted = [monsters[monster_id] for monster_id in spot.fighting(len(party))]
    skills = {link.skill.name: skill_to_dict(link.skill)
              for owner in (*jobs, *hunted) for link in owner.skill_links}
    heroes = [hero_unit(member, member_job) for member, member_job in zip(party, jobs)]
    loot: dict[int, list[dict]] = {}
    drop_rows = await db.execute(select(MonsterDropModel.monster_id, MonsterDropModel.drop_rate, ItemModel)
                                 .join(ItemModel, ItemModel.id == MonsterDropModel.item_id)
                                 .where(MonsterDropModel.monster_id.in_({monster.id for monster in hunted})))
    for monster_id, drop_rate, item in drop_rows.all():
        if not item.id.endswith("_card") and drop_rate > 0:
            loot.setdefault(monster_id, []).append({"item_id": item.id, "name": item.name, "rate": drop_rate})
    live = engine.new_battle(character.id, game_map.id, heroes, skills,
                             [monster_unit(monster, character.level, loot.get(monster.id, []))
                              for monster in hunted])
    live.spot_id = spot.id
    live.background_image = game_map.background_image
    for member in party:
        engine.discard_for(member.id)
    engine.register(live)
    await db.commit()
    sheets = sheets_for({unit["sheet"] for unit in live.units.values()})
    return {"events": [], "state": engine.snapshot(live, sheets)}


"""The battle as it is now (e.g. after a page reload)"""
@router.get("/{battle_id}")
async def get_battle(battle_id: str):
    battle = find_battle(battle_id)
    return engine.snapshot(battle, sheets_for({unit["sheet"] for unit in battle.units.values()}))


async def play(db: AsyncSession, battle_id: str, action) -> dict:
    """Runs the hero's action. Damage taken is saved at once, so the HP stays as it is however the hunt ends
    (victory, defeat, Leave or a closed page)"""
    battle = find_battle(battle_id)
    hp_before = [hero["hp"] for hero in battle.heroes()]
    try:
        events = action(battle)
    except engine.BattleError as error:
        raise HTTPException(status_code=error.status, detail=error.reason)
    if [hero["hp"] for hero in battle.heroes()] != hp_before:
        for hero in battle.heroes():
            await db.execute(update(CharacterModel).where(CharacterModel.id == hero["character_id"])
                             .values(hp=hero["hp"]))
        await db.commit()
    return reply(battle, events)


"""The hero walks to a tile (1 AP per tile of the shortest path)"""
@router.post("/{battle_id}/move")
async def move(battle_id: str, body: BattleMove, db: AsyncSession = Depends(get_session)):
    return await play(db, battle_id, lambda battle: engine.hero_action(battle, "move", col=body.col, row=body.row))


"""The hero uses a skill on a monster"""
@router.post("/{battle_id}/attack")
async def attack(battle_id: str, body: BattleAttack, db: AsyncSession = Depends(get_session)):
    return await play(db, battle_id, lambda battle: engine.hero_action(
        battle, "attack", target_id=body.target_id, skill=body.skill))


"""Turn End: the monsters play (their events come back in order) and the hero's next turn starts"""
@router.post("/{battle_id}/end-turn")
async def end_turn(battle_id: str, db: AsyncSession = Depends(get_session)):
    return await play(db, battle_id, engine.end_hero_turn)


"""The client's turn clock reached zero: ends the turn if the server's clock agrees"""
@router.post("/{battle_id}/timeout")
async def timeout(battle_id: str, db: AsyncSession = Depends(get_session)):
    return await play(db, battle_id, engine.timeout_hero_turn)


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
    fighters = []   # (character, still standing), the leader first
    for hero in battle.heroes():
        member = character if hero["character_id"] == character.id else await db.get(CharacterModel, hero["character_id"])
        if member is not None:
            fighters.append((member, hero["hp"] > 0))
    outcome = await settle_hunt(db, fighters, victory, battle.kills if victory else [], battle.stolen)
    character = await db.get(CharacterModel, battle.character_id, populate_existing=True)
    report = engine.damage_report(battle)
    level_up = character.level if character.level > outcome["level_before"] else None
    await record_battle(db, battle, battle.winner, exp_gained=outcome["gained"], exp_lost=outcome["lost"],
                        level_up=level_up, drops=outcome["drops"])
    engine.BATTLES.pop(battle_id, None)
    if victory:
        spots.remove(battle.map_id, battle.spot_id)
    return {
        "victory": victory,
        "damage_dealt": sum(entry["damage"] for entry in report),
        "monsters": report,
        "damage_taken": battle.damage_taken,
        "exp_gained": outcome["gained"],
        "exp_lost": outcome["lost"],
        "level_up": level_up,
        "drops": outcome["drops"],
        "drops_lost": outcome["drops_lost"],
        "party": outcome["party"],
        "character": CharacterSchemaResponse.model_validate(character),
    }


"""Leave: ends the hunt with no result (pays nothing; the damage taken stays). It still shows in the history"""
@router.delete("/{battle_id}", status_code=status.HTTP_204_NO_CONTENT)
async def leave(battle_id: str, db: AsyncSession = Depends(get_session)):
    battle = engine.BATTLES.pop(battle_id, None)
    if battle is not None and not battle.settled:
        battle.settled = True
        await record_battle(db, battle, "left")
