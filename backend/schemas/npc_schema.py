from pydantic import BaseModel


class NpcSchema(BaseModel):
    name: str
    image: str
    place_id: int | None = None
    greeting: str = ""
    rest_cost: int | None = None   # offers a bed for this many zeny (core/inn.py)
    role: str | None = None   # "vendor": the NPC has Buy / Sell buttons
    dialogue: bool = False   # has lines to say (core/dialogues.py)
