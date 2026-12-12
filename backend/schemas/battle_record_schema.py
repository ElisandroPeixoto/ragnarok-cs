from pydantic import BaseModel, ConfigDict


class BattleRecordSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: float
    map_id: str
    map_name: str
    outcome: str
    rounds: int
    duration: int
    damage_dealt: int
    damage_taken: int
    exp_gained: int
    exp_lost: int
    level_up: int | None
    hp_start: int
    hp_end: int
    monsters: list[dict]
    drops: list[dict]
    stats: dict[str, int]
    log: list[dict]
