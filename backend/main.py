from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from api.v1.api import api_router
from core.config import settings, DBBaseModel
from core.database import engine, Session
from core.starter import give_starters, split_bonus_from_descriptions
from core.classes import add_missing_classes, remove_retired_skills
from core.migrations import add_missing_columns
import models.__all_models


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(DBBaseModel.metadata.create_all)   # tables added after the first deploy (battle_records)
        await connection.run_sync(add_missing_columns)
    async with Session() as db:
        await add_missing_classes(db)
        await remove_retired_skills(db)
        await give_starters(db)
        await split_bonus_from_descriptions(db)
    yield


app = FastAPI(title="Ragnarok Chaos Saga API", version="1.0.0", lifespan=lifespan)
app.include_router(api_router, prefix=settings.API_V1_STR)
# the game's images, for the management panel (management/): /assets/<path as stored in the database>
app.mount("/assets", StaticFiles(directory=Path(__file__).resolve().parent.parent / "assets"), name="assets")

@app.get("/health", include_in_schema=False)
async def health():
    """Render's health check"""
    return {"status": "ok"}


ROOT = Path(__file__).resolve().parent.parent


class SinglePageApp(StaticFiles):
    """A built single-page app: a path with no file (a client-side route, e.g. /map/prontera) gets index.html"""
    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            # (on Windows Starlette hands over the path with backslashes)
            if error.status_code != 404 or path.replace("\\", "/").startswith(("api/", "assets/")):
                raise
            return await super().get_response("index.html", scope)


# the management panel's build (management/dist) lives at /manage and the game's (frontend/dist) at /: both are made
# by `npm run build` and served from the same address as the API, so there is no CORS and no second service
MANAGEMENT_DIST = ROOT / "management" / "dist"
if MANAGEMENT_DIST.is_dir():
    # "/manage" (no slash) would otherwise fall through to the game mounted at "/", which answers with the game's page
    @app.get("/manage", include_in_schema=False)
    async def manage_redirect():
        return RedirectResponse("/manage/")

    app.mount("/manage", SinglePageApp(directory=MANAGEMENT_DIST, html=True), name="management")
GAME_DIST = ROOT / "frontend" / "dist"
if GAME_DIST.is_dir():
    app.mount("/", SinglePageApp(directory=GAME_DIST, html=True), name="game")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8001)
    