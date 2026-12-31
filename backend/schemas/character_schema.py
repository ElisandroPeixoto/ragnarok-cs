from typing import Literal
from pydantic import AliasChoices, BaseModel, Field, computed_field
from core.attributes import MIN_ATTRIBUTE, MAX_ATTRIBUTE
from core.level_progression import exp_progress, exp_to_next, total_exp_for_level


class CharacterSchemaBase(BaseModel):
    name: str


class CharacterSchemaCreate(CharacterSchemaBase):
    gender: Literal["male", "female"] = "male"
    hair: int = 1

class CharacterSchemaPlaceUpdate(BaseModel):
    map_id: str


class CharacterAttributes(BaseModel):
    str: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE)
    agi: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE)
    vit: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE)
    int_: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE, alias="int")
    dex: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE)
    luk: int = Field(ge=MIN_ATTRIBUTE, le=MAX_ATTRIBUTE)


class CharacterParty(BaseModel):
    members: list[int]


class CharacterSkillLevels(BaseModel):
    levels: dict[str, int]


class CharacterSkill(BaseModel):
    name: str
    description: str
    ap_cost: int
    damage: int     # percent of the attack
    range: int
    icon: str
    target: str     # "enemy", "area", "self", "ground" or "passive"
    spell: bool     # damage is a percent of the Magic Attack
    level: int      # 0 = not learned
    max_level: int  # 0 = innate, not levelled
    effects: list[str]   # what it does at levels 1..max_level

    class Config:
        from_attributes = True


class CharacterSchemaResponse(CharacterSchemaBase):
    id: int
    job: str
    level: int
    exp: int
    # the model's `hp_now`: includes what sitting has recovered
    hp: int = Field(validation_alias=AliasChoices("hp_now", "hp"))
    current_map: str
    current_map_id: str
    zeny: int
    max_hp: int
    base_ap: int                # AP gained each turn: the class's, +1 every 10 levels
    base_mp: int                # MP (tiles walked) each turn: the class's
    attributes: dict[str, int]
    attribute_points: int
    stats: dict[str, float]     # derived values (core/attributes.py)
    gear_bonus: dict[str, int] = {}   # what the equipment adds to them, already counted in `stats`
    skills: list[CharacterSkill] = []
    skill_points: int           # still free to spend
    party: list[int] = []       # the companions' ids
    quest_log: list[dict] = []  # the quests in progress (core/quests.py)
    quest_marks: dict[str, str] = {}   # quest icon of the current map's NPCs: name -> "offer" | "active"
    sheet: str | None = None    # "<body sheet>+<head sheet>" (core/sprites.py)
    head: str | None = None     # the head sheet alone, for the face pictures
    gender: str = "male"
    hair: int = 1
    sitting: bool = False
    armed: bool = False         # a usable weapon is equipped (a hunt needs one)
    avatar: str | None = None   # the class's badge image

    class Config:
        from_attributes = True

    @computed_field
    @property
    def exp_progress(self) -> int:
        """EXP accumulated inside the current level (how full the EXP bar is)"""
        return exp_progress(self.level, self.exp)

    @computed_field
    @property
    def exp_needed(self) -> int:
        """EXP the current level asks for to go up (the size of the EXP bar); 0 at the maximum level"""
        return exp_to_next(self.level) or 0

    @computed_field
    @property
    def exp_next_level(self) -> int:
        """TOTAL EXP at which the next level is reached (shown next to `exp`); 0 at the maximum level"""
        return total_exp_for_level(self.level + 1) if exp_to_next(self.level) else 0
