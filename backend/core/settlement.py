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


async def settle_hunt(db: AsyncSession, character: CharacterModel, victory: bool, kills: list[str]) -> dict:
    """Victory: the EXP of every monster killed (by level difference), level-ups and the drops. Defeat: -20% of the
    EXP accumulated in the current level (the level never drops) and nothing for the kills.
    Returns {"gained", "lost", "drops", "drops_lost", "level_before"}; the character is already updated."""
    level_before = character.level
    gained, drops, drops_lost = 0, [], []
    if victory:
        monsters = {}
        for name in set(kills):
            monsters[name] = (await db.execute(select(MonsterModel).where(MonsterModel.name == name))).scalar_one()
        gained = sum(exp_gain(character.level, monsters[name].level, monsters[name].base_exp) for name in kills)
        drops, drops_lost = await drop_items(db, character.id, [monsters[name] for name in kills])
    total = min(character.exp + gained, MAX_EXP)
    level = level_for_exp(total)
    lost = 0
    if not victory:
        progress = exp_progress(level, total)
        lost = progress - exp_after_death(progress)
    character.exp = total - lost
    character.level = level
    if level > level_before:
        character.hp = character.max_hp   # a level up fills the HP (max HP follows the new level)
    await db.commit()
    await db.refresh(character)
    return {"gained": gained, "lost": lost, "drops": drops, "drops_lost": drops_lost, "level_before": level_before}
