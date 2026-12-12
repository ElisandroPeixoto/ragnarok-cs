from sqlalchemy import JSON, Column, Float, ForeignKey, Integer, String
from core.config import DBBaseModel


class BattleRecordModel(DBBaseModel):
    """A finished hunt kept for the history screen: the last RECORDS_KEPT of each character (core/battle_history.py)"""
    __tablename__ = "battle_records"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    character_id: int = Column(Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: float = Column(Float, nullable=False)           # epoch seconds, when the hunt ended
    map_id: str = Column(String, nullable=False)
    map_name: str = Column(String, nullable=False)
    outcome: str = Column(String(10), nullable=False)           # "victory", "defeat" or "left"
    rounds: int = Column(Integer, nullable=False, default=1)
    duration: int = Column(Integer, nullable=False, default=0)  # seconds
    damage_dealt: int = Column(Integer, nullable=False, default=0)
    damage_taken: int = Column(Integer, nullable=False, default=0)
    exp_gained: int = Column(Integer, nullable=False, default=0)
    exp_lost: int = Column(Integer, nullable=False, default=0)
    level_up: int | None = Column(Integer, nullable=True)      # the level reached, if the hunt made it go up
    hp_start: int = Column(Integer, nullable=False, default=0)
    hp_end: int = Column(Integer, nullable=False, default=0)
    monsters = Column(JSON, nullable=False, default=list)       # [{"name", "damage", "killed"}]
    drops = Column(JSON, nullable=False, default=list)          # [{"name", "icon", "amount"}]
    stats = Column(JSON, nullable=False, default=dict)          # hits, misses, criticals of each side
    log = Column(JSON, nullable=False, default=list)            # the battle's log entries
