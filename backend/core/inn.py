"""Sleeping at an inn (docs/personagens.md): who offers a bed, what it costs and where the beds are."""

# (map id, NPC name) -> price in zeny and the beds, as points of the map's stage (pixels, the middle of each mattress)
INNS = {
    ("novice_academy_1f", "Chambermaid"): {"cost": 50, "beds": [(272, 1678), (496, 1678), (640, 1678)]},
}


def rest_cost(map_id: str, npc_name: str) -> int | None:
    """The price of a night with this NPC; None when they offer no bed"""
    inn = INNS.get((map_id, npc_name))
    return inn["cost"] if inn else None


def bed_points(map_id: str) -> list[tuple[int, int]]:
    return [point for (inn_map, _), inn in INNS.items() if inn_map == map_id for point in inn["beds"]]
