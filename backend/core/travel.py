"""Travelling between maps (docs/mapas-e-navegacao.md): which maps a map leads to and how long the walk takes.
The walk is timed here: the client asks to start it, waits and then asks to arrive (or stops it)."""
import time
from sqlalchemy.ext.asyncio import AsyncSession
from models.maps_model import MapModel

DEFAULT_TRAVEL_SECONDS = 5   # a connection with no exit marker of its own
ARRIVAL_GRACE = 0.5          # seconds of tolerance for a client that asks to arrive a little early

# character id -> (destination map id, time the walk ends)
TRIPS: dict[int, tuple[str, float]] = {}


async def route_seconds(db: AsyncSession, from_id: str, to_id: str) -> int | None:
    """Seconds of walking from one map to another (0 = at once, going in or out of a building); None = no route."""
    origin = await db.get(MapModel, from_id)
    if origin is None:
        return None
    for place in origin.places:
        if place.target_map_id == to_id and place.kind == "exit":
            building = place.target_map is not None and place.target_map.parent_map_id is not None
            return 0 if building else place.travel_seconds
    if origin.parent_map_id == to_id:   # out of a building, back to the map it stands in
        return 0
    if any(connection.to_map_id == to_id for connection in origin.connections):
        return DEFAULT_TRAVEL_SECONDS
    return None


def start_trip(character_id: int, to_id: str, seconds: float) -> None:
    TRIPS[character_id] = (to_id, time.monotonic() + seconds)


def finish_trip(character_id: int) -> str | None:
    """The destination if the character has walked the whole way, else None (the trip stays)."""
    trip = TRIPS.get(character_id)
    if trip is None or time.monotonic() < trip[1] - ARRIVAL_GRACE:
        return None
    del TRIPS[character_id]
    return trip[0]


def cancel_trip(character_id: int) -> None:
    TRIPS.pop(character_id, None)
