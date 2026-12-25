from sqlalchemy import Column, Integer, String, Float, ForeignKey
from core.config import DBBaseModel


class MonsterDropModel(DBBaseModel):
    """An item a monster can drop when killed. Each monster has its own chance for the item (the same item can be
    rare for one monster and common for another); the item's drop_rate is only the default for a new drop"""
    __tablename__ = "monster_drops"

    monster_id: int = Column(Integer, ForeignKey("monsters.id"), primary_key=True)
    item_id: str = Column(String(64), ForeignKey("items.id"), primary_key=True)
    drop_rate: float = Column(Float, nullable=False, default=0.0)   # chance in percent (70 = 70%)
