"""Travelling between maps (docs/mapas-e-navegacao.md): which maps a map leads to. The character walks to the way out
on the screen; the server only checks the route and moves it at once."""
from sqlalchemy.ext.asyncio import AsyncSession
from models.maps_model import MapModel


async def has_route(db: AsyncSession, from_id: str, to_id: str) -> bool:
    """Whether one map leads to another: an exit, the way out of a building or a connection."""
    origin = await db.get(MapModel, from_id)
    if origin is None:
        return False
    return (any(place.target_map_id == to_id and place.kind == "exit" for place in origin.places)
            or origin.parent_map_id == to_id
            or any(connection.to_map_id == to_id for connection in origin.connections))
