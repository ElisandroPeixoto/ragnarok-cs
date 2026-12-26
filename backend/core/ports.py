"""The Sailor's destinations (docs/mapas-e-navegacao.md). map_id None = the city is not built yet: the option and its
fare are listed, but the trip is refused. Set the map_id when the city is added to the seed."""
PORT_DESTINATIONS = [
    {"name": "Izlude", "cost": 900, "map_id": "izlude"},
    {"name": "Alberta", "cost": 1500, "map_id": None},
    # the way back is free, so nobody is stranded in a city without the fare
    {"name": "Novice Island", "cost": 0, "map_id": "novice_island"},
]
BOAT_IMAGE = "objects/boat.jpg"
