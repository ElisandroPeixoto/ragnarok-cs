from pydantic import BaseModel
from typing import List, Optional
from schemas.npc_schema import NpcSchema
from schemas.monster_schema import MonsterSchema

class NavigationSchema(BaseModel):
    name: str
    map_id: str
    level_range: str


class ParentMapSchema(BaseModel):
    map_id: str
    name: str


class PlaceTargetSchema(BaseModel):
    map_id: str
    name: str
    level_range: str
    zone: str
    is_building: bool = False


class PlaceSchema(BaseModel):
    id: int
    name: str
    kind: str
    icon: str
    x: float
    y: float
    direction: Optional[str] = None
    travel_seconds: int = 0
    target: Optional[PlaceTargetSchema] = None


class MapSchemaSummary(BaseModel):
    id: str
    name: str


class MapSchemaResponse(BaseModel):
    id: str
    name: str
    level_range: str
    town_image: Optional[str] = None
    background_image: Optional[str] = None
    about: str
    zone: str
    parent_map: Optional[ParentMapSchema] = None
    grid: Optional[dict] = None   # the walkable tiles (core/map_grid.py)
    places: List[PlaceSchema]
    npcs: List[NpcSchema]
    monsters: List[MonsterSchema]
    navigation: List[NavigationSchema]