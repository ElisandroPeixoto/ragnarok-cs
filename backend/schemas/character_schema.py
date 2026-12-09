from typing import Literal
from pydantic import AliasChoices, BaseModel, Field, computed_field
from core.level_progression import exp_progress, exp_to_next, total_exp_for_level


class CharacterSchemaBase(BaseModel):
    name: str


class CharacterSchemaCreate(CharacterSchemaBase):
    gender: Literal["male", "female"] = "male"
    hair: int = 1

class CharacterSchemaPlaceUpdate(BaseModel):
    map_id: str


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
    max_sp: int
    sheet: str | None = None    # "<body sheet>+<head sheet>" (core/sprites.py)
    head: str | None = None     # the head sheet alone, for the face pictures
    gender: str = "male"
    hair: int = 1
    sitting: bool = False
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
