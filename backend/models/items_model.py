from sqlalchemy import Column, String, Float, Integer
from core.config import DBBaseModel
from core.equipment import bonus_lines


class ItemModel(DBBaseModel):
    """An item of the game (catalogue). What a character carries lives in CharacterItemModel, and which monsters
    drop it in MonsterDropModel"""
    __tablename__ = "items"

    id: str = Column(String(64), primary_key=True)
    name: str = Column(String(255), nullable=False)
    type: str = Column(String(30), nullable=False, default="Misc")     # Misc for now; later Helmet, Armor, Sword...
    description: str = Column(String, nullable=False, default="")
    drop_rate: float = Column(Float, nullable=False, default=0.0)        # default chance in percent for a new drop (each monster's own chance is MonsterDropModel.drop_rate)
    sell_price: int = Column(Integer, nullable=False, default=0)         # zeny a merchant pays for one unit
    job: str | None = Column(String(255), nullable=True)                 # only this class may equip it; None = anyone
    icon: str | None = Column(String, nullable=True)                     # inventory icon, path under assets/
    collection: str | None = Column(String, nullable=True)               # picture of the details pop up

    @property
    def bonus(self) -> list[str]:
        return bonus_lines(self.id)

    @property
    def permanent(self) -> bool:
        """A starting weapon or a piece of the first set: never sold or destroyed (it cannot be got again)"""
        # core/starter.py STARTERS and core/equipment.py NOVICE_GEAR
        return self.id in ("novice_knife", "basic_sword", "freshman_hat", "cotton_shirt", "sandals", "hood")
