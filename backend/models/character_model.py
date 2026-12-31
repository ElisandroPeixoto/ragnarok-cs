from core import attributes as rules
from core.config import DBBaseModel
from core.rest import rested_hp
from core.inventory_rules import is_usable_weapon, EQUIP_SLOTS
from core.sprites import character_sheet, head_name
from core import skills as skill_rules
from core.quests import bag_counts, quest_log
from core.dialogues import quest_marks
from core.equipment import gear_bonus
from sqlalchemy import JSON, Column, Float, Integer, String, ForeignKey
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
    current_map: str = Column(String, default="Novice Island", nullable=False)
    current_map_id: str = Column(String, default="novice_island", nullable=False)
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
    # skill name -> level, only the learned ones (core/skills.py); the free points follow from the level
    skill_levels: dict = Column(JSON, nullable=False, default=dict)
    party: list = Column(JSON, nullable=False, default=list)   # ids of the companions (core/party.py)
    quests: dict = Column(JSON, nullable=False, default=dict)   # quest id -> where received, pinned (core/quests.py)
    # SP left the game; still mapped because existing databases require a value in the column
    max_sp: int = Column(Integer, nullable=False, default=10)
    gender: str = Column(String(10), nullable=False, default="male")
    hair: int = Column(Integer, nullable=False, default=1)           # the head sheet: <hair>_<gender>
    sitting_since: float | None = Column(Float, nullable=True)       # epoch seconds; None = standing (core/rest.py)

    job_data = relationship("JobModel", lazy="selectin")   # the class: sprite sheet and badge for the client

    # read only: the inventory rows are written and deleted on their own (endpoints/inventory.py)
    carried = relationship("CharacterItemModel", lazy="selectin", viewonly=True)

    @property
    def quest_log(self) -> list[dict]:
        return quest_log(self.quests, self.level, bag_counts(self.carried))

    @property
    def quest_marks(self) -> dict[str, str]:
        return quest_marks(self.current_map_id, self.quests)

    @property
    def armed(self) -> bool:
        """Whether there is a usable weapon in the hands: without one the character cannot hunt"""
        return any(is_usable_weapon(entry.slot, entry.item.type, entry.item.job, self.job) for entry in self.carried)

    @property
    def sheet(self) -> str | None:
        headgear = next((entry.item_id for entry in self.carried if entry.slot == "head"), None)
        return character_sheet(self.job_data.sheet, self.gender, self.hair, headgear) if self.job_data else None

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
        stats = skill_rules.apply_passives(rules.derived(self.level, self.attributes), self.learned_skills, weapons)
        for stat, value in self.gear_bonus.items():
            stats[stat] += value
        return stats

    @property
    def gear_bonus(self) -> dict[str, int]:
        """What the equipped items add to the derived values (core/equipment.py)"""
        return gear_bonus(entry.item_id for entry in self.carried if entry.slot in EQUIP_SLOTS)

    @property
    def max_hp(self) -> int:
        """Follows from level and VIT (the old `max_hp` column of existing databases is no longer used)"""
        return rules.max_hp(self.level, self.attributes["vit"])

    @property
    def base_ap(self) -> int:
        """The class's AP plus 1 for every 10 levels (core/attributes.py)"""
        return rules.base_ap(self.job_data.max_ap if self.job_data else 0, self.level)

    @property
    def base_mp(self) -> int:
        """Tiles walked per turn: the class's"""
        return self.job_data.max_mp if self.job_data else 0

    @property
    def class_skills(self) -> list:
        return [link.skill for link in self.job_data.skill_links] if self.job_data else []

    @property
    def learned_skills(self) -> dict[str, int]:
        """The class's skills with at least one point -> level"""
        saved = self.skill_levels or {}
        return {skill.name: min(saved[skill.name], skill_rules.MAX_SKILL_LEVEL) for skill in self.class_skills
                if skill.name not in skill_rules.INNATE and saved.get(skill.name, 0) > 0}

    @property
    def skill_points(self) -> int:
        return max(0, skill_rules.total_skill_points(self.level) - sum(self.learned_skills.values()))

    @property
    def skills(self) -> list[dict]:
        """The class's skills as they are for this character (max_level 0 = innate, not levelled)"""
        learned, result = self.learned_skills, []
        for skill in self.class_skills:
            maximum = 0 if skill.name in skill_rules.INNATE else skill_rules.MAX_SKILL_LEVEL
            level = learned.get(skill.name, 0)
            result.append({
                "name": skill.name, "description": skill.description, "ap_cost": skill.ap_cost,
                "damage": skill_rules.damage_at(skill.damage, level), "range": skill.range, "icon": skill.icon,
                "target": skill.target, "spell": skill.spell, "level": level, "max_level": maximum,
                # what it does at each level, so the screen can show a point before it is saved
                "effects": [skill_rules.describe(skill.name, skill.damage, each) for each in range(1, maximum + 1)],
            })
        return result

    @property
    def hp_now(self) -> int:
        """`hp` plus what has been recovered by sitting"""
        return rested_hp(self.hp, self.max_hp, self.sitting_since, self.stats["hp_regen"])

    @property
    def avatar(self) -> str | None:
        return self.job_data.avatar or None if self.job_data else None
