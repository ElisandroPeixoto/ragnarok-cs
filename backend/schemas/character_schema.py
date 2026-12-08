from pydantic import BaseModel, computed_field
from core.level_progression import exp_progress, exp_to_next, total_exp_for_level


class CharacterSchemaBase(BaseModel):
    name: str


class CharacterSchemaCreate(CharacterSchemaBase):
    pass

class CharacterSchemaPlaceUpdate(BaseModel):
    map_id: str


class CharacterSchemaResponse(CharacterSchemaBase):
    id: int
    job: str
    level: int
    exp: int
    hp: int
    current_map: str
    current_map_id: str
    zeny: int
    max_hp: int
    max_sp: int
    sheet: str | None = None    # the class's sprite sheet (assets/sprites/characters/<sheet>/)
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
