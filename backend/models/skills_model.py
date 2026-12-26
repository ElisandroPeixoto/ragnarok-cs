from sqlalchemy import Column, Integer, String
from core.config import DBBaseModel
from core.skills import SPELLS, target_of


class SkillModel(DBBaseModel):
    __tablename__ = "skills"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(255), nullable=False, unique=True)
    ap_cost: int = Column(Integer, nullable=False, default=1)
    damage: int = Column(Integer, nullable=False, default=0)   # percent of the attacker's attack
    range: int = Column(Integer, nullable=False, default=1)
    icon: str = Column(String, nullable=False, default="")
    description: str = Column(String, nullable=False, default="")

    @property
    def target(self) -> str:
        """"enemy", "area", "self", "ground" or "passive" (core/skills.py)"""
        return target_of(self.name)

    @property
    def spell(self) -> bool:
        return self.name in SPELLS
