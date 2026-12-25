"""Schemas of the management (admin) API, see docs/gerenciamento.md"""
from typing import Optional
from pydantic import BaseModel, Field


class AdminCharacterUpdate(BaseModel):
    """Every field is optional: only what is sent changes. `level` sets the total EXP to the start of that level"""
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    job: Optional[str] = None
    level: Optional[int] = Field(default=None, ge=1)
    exp: Optional[int] = Field(default=None, ge=0)
    zeny: Optional[int] = Field(default=None, ge=0)
    hp: Optional[int] = Field(default=None, ge=0)
    max_sp: Optional[int] = Field(default=None, ge=0)
    current_map_id: Optional[str] = None


class AdminDrop(BaseModel):
    item_id: str
    drop_rate: float = Field(ge=0, le=100)   # this monster's chance for the item, in percent


class AdminMonsterUpdate(BaseModel):
    sheet: Optional[str] = None
    ai: Optional[str] = None
    level: Optional[int] = Field(default=None, ge=1)
    base_exp: Optional[int] = Field(default=None, ge=0)
    max_hp: Optional[int] = Field(default=None, ge=1)
    max_ap: Optional[int] = Field(default=None, ge=0)
    attack: Optional[int] = Field(default=None, ge=0)
    magic_attack: Optional[int] = Field(default=None, ge=0)
    long_range_attack: Optional[int] = Field(default=None, ge=0)
    defense: Optional[int] = Field(default=None, ge=0)
    magic_defense: Optional[int] = Field(default=None, ge=0)
    hit: Optional[int] = Field(default=None, ge=0)
    flee: Optional[int] = Field(default=None, ge=0)
    critical: Optional[float] = Field(default=None, ge=0, le=100)
    aspd: Optional[int] = Field(default=None, ge=0)
    cast_reduction: Optional[int] = Field(default=None, ge=0, le=100)
    hp_regen: Optional[int] = Field(default=None, ge=0)
    drops: Optional[list[AdminDrop]] = None   # replaces the monster's whole drop list


class AdminJobUpdate(BaseModel):
    sheet: Optional[str] = None
    avatar: Optional[str] = None
    max_ap: Optional[int] = Field(default=None, ge=0)


class AdminItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    type: Optional[str] = None
    description: Optional[str] = None
    drop_rate: Optional[float] = Field(default=None, ge=0, le=100)
    sell_price: Optional[int] = Field(default=None, ge=0)


class AdminMapUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    level_range: Optional[str] = Field(default=None, max_length=30)
    zone: Optional[str] = None
    about: Optional[str] = None
    town_image: Optional[str] = None         # path under assets/ (None/"" = an empty square)
    background_image: Optional[str] = None


class AdminPlaceUpdate(BaseModel):
    """A route (exit) of a map: where its marker is, its compass label and how long the walk takes"""
    direction: Optional[str] = Field(default=None, max_length=30)
    travel_seconds: Optional[int] = Field(default=None, ge=0, le=600)   # 0 = the access is instant
    x: Optional[float] = Field(default=None, ge=0, le=1)
    y: Optional[float] = Field(default=None, ge=0, le=1)
