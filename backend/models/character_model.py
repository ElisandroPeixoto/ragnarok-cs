from core import attributes as rules
from core.config import DBBaseModel
from core.rest import rested_hp
from core.inventory_rules import is_usable_weapon
from core.sprites import character_sheet, head_name
from core.skills import apply_passives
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
    current_map: str = Column(String, default="Training Grounds", nullable=False)
    current_map_id: str = Column(String, default="training_grounds", nullable=False)
    zeny: int = Column(Integer, nullable=False, default=0)   # whole zeny, no decimals
    # not used any more (max_hp is derived); still mapped because existing databases require a value in the column
    stored_max_hp: int = Column("max_hp", Integer, nullable=False, default=50)
    # base attributes (core/attributes.py); the free points follow from the level
    stat_str: int = Column(Integer, nullable=False, default=1)
    stat_agi: int = Column(Integer, nullable=False, default=1)
    stat_vit: int = Column(Integer, nullable=False, default=1)
    stat_int: int = Column(Integer, nullable=False, default=1)
    stat_dex: int = Column(Integer, nullable=False, default=1)
    stat_luk: int = Column(Integer, nullable=False, default=1)
    max_sp: int = Column(Integer, nullable=False, default=10)
    gender: str = Column(String(10), nullable=False, default="male")
    hair: int = Column(Integer, nullable=False, default=1)           # the head sheet: <hair>_<gender>
    sitting_since: float | None = Column(Float, nullable=True)       # epoch seconds; None = standing (core/rest.py)

    job_data = relationship("JobModel", lazy="selectin")   # the class: sprite sheet and badge for the client

    # read only: the inventory rows are written and deleted on their own (endpoints/inventory.py)
    carried = relationship("CharacterItemModel", lazy="selectin", viewonly=True)

    @property
    def armed(self) -> bool:
        """Whether there is a usable weapon in the hands: without one the character cannot hunt"""
        return any(is_usable_weapon(entry.slot, entry.item.type, entry.item.job, self.job) for entry in self.carried)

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
    def attributes(self) -> dict:
        # a column not flushed yet is still None: it will be the minimum
        return {name: getattr(self, f"stat_{name}") or rules.MIN_ATTRIBUTE for name in rules.ATTRIBUTES}

    @property
    def attribute_points(self) -> int:
        return max(0, rules.total_points(self.level) - rules.spent_points(self.attributes))

    @property
    def stats(self) -> dict:
        weapons = {entry.item.type for entry in self.carried
                   if is_usable_weapon(entry.slot, entry.item.type, entry.item.job, self.job)}
        return apply_passives(rules.derived(self.level, self.attributes), [skill.name for skill in self.skills], weapons)

    @property
    def max_hp(self) -> int:
        """Follows from level and VIT (the old `max_hp` column of existing databases is no longer used)"""
        return rules.max_hp(self.level, self.attributes["vit"])

    @property
    def base_ap(self) -> int:
        """The class's AP plus 1 for every 10 levels (core/attributes.py)"""
        return rules.base_ap(self.job_data.max_ap if self.job_data else 0, self.level)

    @property
    def skills(self) -> list:
        return [link.skill for link in self.job_data.skill_links] if self.job_data else []

    @property
    def hp_now(self) -> int:
        """`hp` plus what has been recovered by sitting"""
        return rested_hp(self.hp, self.max_hp, self.sitting_since, self.stats["hp_regen"])

    @property
    def avatar(self) -> str | None:
        return self.job_data.avatar or None if self.job_data else None
