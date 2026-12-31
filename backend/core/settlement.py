"""Settles a finished hunt on the database: EXP, level, death penalty and drops
(docs/regra-de-experiencia.md, docs/progressao-de-level.md, docs/inventario.md)."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.character_model import CharacterModel
from models.items_model import ItemModel
from models.monster_drop_model import MonsterDropModel
from models.monsters_model import MonsterModel
from core.drop_rules import roll_drops
from core.exp_rule import exp_gain, exp_after_death
from core.inventory import give_item
from core.quests import record_kills
from core.level_progression import MAX_EXP, level_for_exp, exp_progress


async def drop_items(db: AsyncSession, character_id: int, killed: list[MonsterModel]) -> tuple[list, list]:
    """Rolls the drops of the monsters killed and gives them to the character. Returns (dropped, did not fit)"""
    rows = (await db.execute(select(MonsterDropModel.monster_id, MonsterDropModel.drop_rate, ItemModel)
                             .join(ItemModel, ItemModel.id == MonsterDropModel.item_id)
                             .where(MonsterDropModel.monster_id.in_({monster.id for monster in killed})))).all()
    tables: dict[int, list[tuple[str, float]]] = {}
    items = {}
    for monster_id, drop_rate, item in rows:
        tables.setdefault(monster_id, []).append((item.id, drop_rate))
        items[item.id] = item
    dropped = roll_drops([tables.get(monster.id, []) for monster in killed])
    drops, drops_lost = [], []
    for item_id, amount in dropped.items():
        item = items[item_id]
        left_out = await give_item(db, character_id, item, amount)
        if amount - left_out:
            drops.append({"item_id": item.id, "name": item.name, "icon": item.icon, "amount": amount - left_out})
        if left_out:
            drops_lost.append({"item_id": item.id, "name": item.name, "icon": item.icon, "amount": left_out})
    return drops, drops_lost


async def give_stolen(db: AsyncSession, leader_id: int, stolen: list[tuple[int, str]]) -> list[dict]:
    """Hands each thief what they took. Returns what reached the leader, in the shape of the drops"""
    taken = []
    for character_id, item_id in stolen:
        item = await db.get(ItemModel, item_id)
        if item is None or await give_item(db, character_id, item, 1):
            continue   # the bag is full
        await db.flush()
        if character_id == leader_id:
            taken.append({"item_id": item.id, "name": item.name, "icon": item.icon, "amount": 1})
    return taken


def add_exp(character: CharacterModel, gained: int) -> None:
    """Adds EXP and levels up"""
    level_before = character.level
    character.exp = min(character.exp + gained, MAX_EXP)
    character.level = level_for_exp(character.exp)
    if character.level > level_before:
        character.hp = character.max_hp   # a level up fills the HP (max HP follows the new level)


def _apply(character: CharacterModel, gained: int, died_hunt: bool) -> int:
    """Adds the EXP and levels up, or takes the death penalty. Returns the EXP lost."""
    if not died_hunt:
        add_exp(character, gained)
        return 0
    progress = exp_progress(character.level, character.exp)
    lost = progress - exp_after_death(progress)
    character.exp -= lost
    return lost


async def settle_hunt(db: AsyncSession, fighters: list[tuple[CharacterModel, bool]], victory: bool,
                      kills: list[str], stolen: list[tuple[int, str]] = ()) -> dict:
    """`fighters`: (character, still standing), the leader first. Victory: the EXP of every monster killed (by level
    difference), split between those standing, with level-ups; the drops go to the leader. The fallen of a won hunt
    neither gain nor lose. Defeat: everyone loses 20% of the EXP accumulated in the current level (the level never
    drops). Returns the leader's numbers ({"gained", "lost", "drops", "drops_lost", "level_before"}) and `party`, the
    companions'; the characters are already updated."""
    leader = fighters[0][0]
    drops, drops_lost, monsters = [], [], {}
    if victory:
        for name in set(kills):
            monsters[name] = (await db.execute(select(MonsterModel).where(MonsterModel.name == name))).scalar_one()
        drops, drops_lost = await drop_items(db, leader.id, [monsters[name] for name in kills])
        leader.quests = record_kills(leader.quests, kills)   # what the quests ask to hunt
    for entry in await give_stolen(db, leader.id, stolen):   # kept however the hunt ends
        same = next((drop for drop in drops if drop["item_id"] == entry["item_id"]), None)
        if same:
            same["amount"] += 1
        else:
            drops.append(entry)
    standing = sum(alive for _, alive in fighters)
    results = []
    for character, alive in fighters:
        level_before = character.level
        gained = 0
        if victory and alive:
            gained = sum(exp_gain(character.level, monsters[name].level, monsters[name].base_exp)
                         for name in kills) // standing
        lost = _apply(character, gained, not victory)
        results.append({"name": character.name, "gained": gained, "lost": lost, "fallen": not alive,
                        "level_before": level_before,
                        "level_up": character.level if character.level > level_before else None})
    await db.commit()
    mine = results[0]
    return {"gained": mine["gained"], "lost": mine["lost"], "drops": drops, "drops_lost": drops_lost,
            "level_before": mine["level_before"],
            "party": [{key: entry[key] for key in ("name", "gained", "lost", "fallen", "level_up")}
                      for entry in results[1:]]}
