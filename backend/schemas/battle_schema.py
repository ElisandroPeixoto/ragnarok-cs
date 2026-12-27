from pydantic import BaseModel


class BattleSchemaCreate(BaseModel):
    character_id: int
    map_id: str
    spot_id: str


class BattleMove(BaseModel):
    col: int
    row: int


class BattleAttack(BaseModel):
    target_id: str
    skill: str
