from fastapi import APIRouter, status, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, cast
from models.maps_model import MapModel
from schemas.map_schema import MapSchemaResponse, MapSchemaSummary
from core.deps import get_session
from core.attributes import MONSTER_STATS
from core.map_grid import build_grid
from core.party import party_size
from core.spots import spots_of
from models.character_model import CharacterModel
from sqlalchemy.orm import selectinload
from models.map_monster_model import MapMonsterModel
from models.map_connection_model import MapConnectionModel
from models.map_place_model import MapPlaceModel
from core.dialogues import DIALOGUES
from core.inn import rest_cost

router = APIRouter()


def place_to_dict(place: MapPlaceModel) -> dict:
    target = place.target_map
    return {
        "id": place.id, "name": place.name, "kind": place.kind, "icon": place.icon,
        "x": place.x, "y": place.y, "direction": place.direction,
        "target": {"map_id": target.id, "name": target.name, "level_range": target.level_range,
                   "zone": target.zone, "is_building": target.parent_map_id is not None} if target else None,
    }


def monster_details(monster) -> dict:
    """What the Details pop up shows: the monster's combat values (AP is its base AP per turn)"""
    return {"max_hp": monster.max_hp, "base_ap": monster.max_ap, "base_mp": monster.max_mp, "ai": monster.ai,
            **{stat: getattr(monster, stat) for stat in MONSTER_STATS}}


def to_response(map_model: MapModel) -> dict:
    """Flatten ORM relations into the shape the frontend already consumes"""
    return {
        "id": map_model.id,
        "name": map_model.name,
        "level_range": map_model.level_range,
        "town_image": map_model.town_image,
        "background_image": map_model.background_image,
        "about": map_model.about,
        "zone": map_model.zone,
        "parent_map": ({"map_id": map_model.parent_map.id, "name": map_model.parent_map.name}
                       if map_model.parent_map else None),
        "places": [place_to_dict(place) for place in map_model.places],
        "grid": build_grid(map_model.id, map_model.places, map_model.npcs),
        "npcs": [{"name": npc.name, "image": npc.image, "place_id": npc.place_id, "greeting": npc.greeting,
                  "role": npc.role, "dialogue": (map_model.id, npc.name) in DIALOGUES,
                  "rest_cost": rest_cost(map_model.id, npc.name)}
                 for npc in map_model.npcs],
        "monsters": [{"name": monster_spawn.monster.name,
                      "sheet": monster_spawn.monster.sheet,
                      "level": monster_spawn.monster.level,
                      "base_exp": monster_spawn.monster.base_exp,
                      "spawn_rate": monster_spawn.spawn_rate,
                      "details": monster_details(monster_spawn.monster)} for monster_spawn in map_model.monster_spawns],
        "navigation":[{"name": connection.to_map.name,
                       "map_id": connection.to_map.id,
                       "level_range": connection.to_map.level_range} for connection in map_model.connections],

    }


"""Retrieve all the maps (id + name)"""
@router.get("/", status_code=status.HTTP_200_OK, response_model=List[MapSchemaSummary])
async def get_maps(db: AsyncSession = Depends(get_session)):
    result = await db.execute(select(MapModel))
    return result.scalars().all()


"""The groups of monsters standing on the map, as this character would fight them (a party brings more)"""
@router.get("/{map_id}/spots", status_code=status.HTTP_200_OK)
async def get_spots(map_id: str, character_id: int, db: AsyncSession = Depends(get_session)):
    character = await db.get(CharacterModel, character_id)
    if character is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found")
    query = (select(MapModel).where(MapModel.id == map_id)
             .options(selectinload(MapModel.npcs), selectinload(MapModel.places),
                      selectinload(MapModel.monster_spawns).selectinload(MapMonsterModel.monster)))
    game_map = (await db.execute(query)).scalar_one_or_none()
    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")
    grid = build_grid(game_map.id, game_map.places, game_map.npcs)
    if grid is None:
        return []
    names = {spawn.monster_id: spawn.monster.name for spawn in game_map.monster_spawns}
    size = await party_size(db, character)
    return [{"id": spot.id, "tile": spot.tile, "monsters": [names[monster] for monster in spot.fighting(size)]}
            for spot in spots_of(game_map.id, game_map.monster_spawns, grid)]


"""Retrieve a map with its NPCs, monsters and navigation"""
@router.get("/{map_id}", status_code=status.HTTP_200_OK, response_model=MapSchemaResponse)
async def get_map_by_id(map_id: str, db: AsyncSession = Depends(get_session)):
    query = (
        select(MapModel)
        .where(MapModel.id == map_id)
        .options(
            selectinload(MapModel.npcs),
            selectinload(MapModel.places).selectinload(MapPlaceModel.target_map),
            selectinload(MapModel.monster_spawns).selectinload(MapMonsterModel.monster),
            selectinload(MapModel.connections).selectinload(MapConnectionModel.to_map),
        )
    )
    result = await db.execute(query)
    game_map = result.scalar_one_or_none()

    if game_map is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Map not found")

    return to_response(game_map)
