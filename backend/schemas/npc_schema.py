from pydantic import BaseModel


class NpcSchema(BaseModel):
    name: str
    image: str
    place_id: int | None = None
    greeting: str = ""
    role: str | None = None   # "vendor": the NPC has Buy / Sell buttons
    dialogue: bool = False   # has lines to say (core/dialogues.py)
