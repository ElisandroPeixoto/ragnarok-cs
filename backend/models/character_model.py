from core.config import DBBaseModel
from core.rest import rested_hp
from core.sprites import character_sheet, head_name
from sqlalchemy import Column, Float, Integer, String, ForeignKey
from sqlalchemy.orm import relationship


class CharacterModel(DBBaseModel):
    """Database model for characters"""
    __tablename__ = "characters"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(255), nullable=False)
    job: str = Column(String(255), ForeignKey("jobs.name"), nullable=False, default="Novice")
    level: int = Column(Integer, nullable=False, default=1)
    exp: int = Column(Integer, nullable=False, default=0)
    hp: int = Column(Integer, nullable=False, default=50)
    current_map: str = Column(String, default="Academy Port", nullable=False)
    current_map_id: str = Column(String, default="academy_port", nullable=False)
    zeny: int = Column(Integer, nullable=False, default=0)   # whole zeny, no decimals
    max_hp: int = Column(Integer, nullable=False, default=50)
    max_sp: int = Column(Integer, nullable=False, default=10)
    gender: str = Column(String(10), nullable=False, default="male")
    hair: int = Column(Integer, nullable=False, default=1)           # the head sheet: <hair>_<gender>
    sitting_since: float | None = Column(Float, nullable=True)       # epoch seconds; None = standing (core/rest.py)

    job_data = relationship("JobModel", lazy="selectin")   # the class: sprite sheet and badge for the client

    @property
    def sheet(self) -> str | None:
        return character_sheet(self.job_data.sheet, self.gender, self.hair) if self.job_data else None

    @property
    def head(self) -> str:
        return head_name(self.hair, self.gender)

    @property
    def sitting(self) -> bool:
        return self.sitting_since is not None

    @property
    def hp_now(self) -> int:
        """`hp` plus what has been recovered by sitting"""
        return rested_hp(self.hp, self.max_hp, self.sitting_since)

    @property
    def avatar(self) -> str | None:
        return self.job_data.avatar or None if self.job_data else None
