from fastapi import APIRouter, Depends
from core.deps import require_admin
from api.v1.endpoints.characters import router as characters_router  # noqa
from api.v1.endpoints.maps import router as maps_router  # noqa
from api.v1.endpoints.battles import router as battles_router  # noqa
from api.v1.endpoints.inventory import router as inventory_router  # noqa
from api.v1.endpoints.sprites import router as sprites_router  # noqa
from api.v1.endpoints.game import router as game_router  # noqa
from api.v1.endpoints.ports import router as ports_router  # noqa
from api.v1.endpoints.quests import router as quests_router  # noqa
from api.v1.endpoints.admin import router as admin_router  # noqa


api_router = APIRouter()

api_router.include_router(characters_router, prefix="/characters", tags=["characters"])
api_router.include_router(inventory_router, prefix="/characters", tags=["inventory"])
api_router.include_router(quests_router, prefix="/characters", tags=["quests"])
api_router.include_router(maps_router, prefix="/maps", tags=["maps"])
api_router.include_router(battles_router, prefix="/battles", tags=["battles"])
api_router.include_router(sprites_router, prefix="/sprites", tags=["sprites"])
api_router.include_router(game_router, prefix="/game", tags=["game"])
api_router.include_router(ports_router, prefix="/ports", tags=["ports"])
api_router.include_router(admin_router, prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])
