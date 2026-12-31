from sqlalchemy import Column, Float, Integer, String
from sqlalchemy.orm import relationship
from core.config import DBBaseModel


class MonsterModel(DBBaseModel):
    __tablename__ = "monsters"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(255), nullable=False, unique=True)
    sheet: str = Column(String, nullable=False)   # sprite sheet: battle sprite and map/card picture
    level: int = Column(Integer, nullable=False, default=1)
    base_exp: int = Column(Integer, nullable=False, default=0)   # EXP for a kill at a similar level (see docs/regra-de-experiencia.md)

    # Battle data
    max_hp: int = Column(Integer, nullable=False, default=50)
    max_ap: int = Column(Integer, nullable=False, default=3)
    max_mp: int = Column(Integer, nullable=False, default=2)   # tiles walked per turn
    # combat values (core/attributes.MONSTER_STATS); magic, long range, cast time and HP regen are not used yet
    attack: int = Column(Integer, nullable=False, default=4)
    magic_attack: int = Column(Integer, nullable=False, default=2)
    long_range_attack: int = Column(Integer, nullable=False, default=2)
    defense: int = Column(Integer, nullable=False, default=1)
    magic_defense: int = Column(Integer, nullable=False, default=1)
    hit: int = Column(Integer, nullable=False, default=2)
    flee: int = Column(Integer, nullable=False, default=2)
    critical: float = Column(Float, nullable=False, default=1.3)   # percent
    aspd: int = Column(Integer, nullable=False, default=1)
    cast_reduction: int = Column(Integer, nullable=False, default=0)   # percent
    hp_regen: int = Column(Integer, nullable=False, default=2)
    ai: str = Column(String(50), nullable=False, default="passive")
    offset_x: int = Column(Integer, nullable=False, default=0)
    offset_y: int = Column(Integer, nullable=False, default=0)

    skill_links = relationship("MonsterSkillModel", order_by="MonsterSkillModel.slot", lazy="selectin")
