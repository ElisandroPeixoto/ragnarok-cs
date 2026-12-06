from core.config import DBBaseModel
from sqlalchemy import Column, Integer, String, ForeignKey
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

    job_data = relationship("JobModel", lazy="selectin")   # the class: sprite sheet and badge for the client

    @property
    def sheet(self) -> str | None:
        return self.job_data.sheet if self.job_data else None

    @property
    def avatar(self) -> str | None:
        return self.job_data.avatar or None if self.job_data else None
