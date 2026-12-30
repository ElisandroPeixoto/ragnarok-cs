# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Ragnarok Chaos Saga: a Ragnarok Online–themed desktop RPG. Two Python processes:

- `backend/` — FastAPI + async SQLAlchemy (SQLite via aiosqlite), serves `/api/v1/characters` and `/api/v1/maps` on port **8001**.
- `frontend/` — React 18 + TypeScript + Vite game client (responsive, mobile friendly). It only displays state and sends the player's actions; **all game rules live in the backend** (battle, EXP, drops, travel, prices). Dev server on port 5174, proxying `/api` and `/assets` to the backend.
- `management/` — React 18 + Vite admin panel (port 5173, light theme) that edits the game data through `/api/v1/admin` (`backend/api/v1/endpoints/admin.py`, password-protected: `ADMIN_PASSWORD` from the environment, `backend/.env` locally; unset = every admin request gets 503): characters, monsters (sprite sheet, combat mode from `AI_MODES` — keep it in sync with `backend/core/battle_engine.py` `BEHAVIORS` —, combat values, drops), classes and items (drop rate). Sprite sheets are not uploaded or edited there; `GET /sprites` only feeds the previews. Vite proxies `/api` and `/assets` to the backend, which serves `assets/` as static files. `seed_data.py` overwrites monsters/jobs/items/drops on every run, undoing panel edits. See `docs/gerenciamento.md`.

The game's version is `version` in `frontend/package.json` (shown on the start page and under the sidebar, `__APP_VERSION__`); history and release steps in `docs/versoes.md`.

There is no test suite or linter config; `npx tsc --noEmit` in `frontend/` is the type check. Comments and docstrings are written in English. Hosted deploy (one Render service `rcs-api` + Supabase, `render.yaml`, `requirements-api.txt`, `DATABASE_URL`, `ADMIN_PASSWORD`; FastAPI serves the game at `/`, the panel at `/manage`): see `docs/deploy.md`. Detailed, human-oriented docs (in Portuguese) live in `docs/`; keep them in sync when changing behavior they describe.

## Commands

Management panel (from the repo root; starts the backend if needed, runs `npm install` the first time, opens http://localhost:5173):

```powershell
.\scripts\management.ps1
```

Game (backend + React dev server, opens http://localhost:5174; `.\scripts\game.ps1` also starts the panel):

```powershell
.\scripts\application.ps1
```

The backend uses imports relative to its folder (`from core.config import ...`), so run it **from inside `backend/`**:

```bash
pip install -r requirements.txt
```

```bash
cd backend && python seed_data.py   # creates tables + inserts maps/NPCs/monsters (idempotent); creates ./ragnarokcs.db
```

```bash
cd backend && python main.py        # uvicorn on 0.0.0.0:8001
```

```bash
cd frontend && npm install && npm run dev   # Vite on 5174; `npm run build` makes frontend/dist, which the backend serves at /
```

In production (and when `frontend/dist` and `management/dist` exist) the backend itself serves the game at `/` and the panel at `/manage` (`SinglePageApp` in `backend/main.py`, falling back to `index.html` except for `api/` paths).

Sprite pipeline (RO `.spr`/`.act` sources live in the git-ignored `art_source/`):

```bash
python tools/ro_to_sheet.py art_source/novice novice --head art_source/novice_head --weapon art_source/weapon --preview preview.png
```

Outputs `assets/sprites/characters/<name>/` (a single-sheet player; the game no longer reads that layout) or `assets/sprites/monsters/<name>/` (monsters) with `<name>_sheet.png` + `<name>.json`: frame size, anchor = feet position, and `clips` keyed `<anim>_<facing>` (combat clips on se/sw/nw/ne; players also get `stand_s`, the front-facing out-of-combat pose with head turns), each with a `box` of its drawn area. The sheet JSON is served by `GET /api/v1/sprites/{name}`.

Player characters are two sheets per gender, `assets/sprites/characters/<male|female>/jobs/<folder>/<job>_<gender>` (body with weapon) and `.../heads/<n>_<gender>/` (`core/sprites.py`), with the same clips including `sit_s`; the API sends `sheet = "<body>+<head>"` plus `head`, and `frontend/src/lib/characterSheet.ts` composes them once into one sheet (`jobs.sheet` stores the name without the gender). `ro_to_sheet.py` does not produce this layout yet. The battle canvas uses `idle_*` etc.; character selection/creation/profile use `stand_s` via `JobSprite` and monsters loop `idle_sw` via `MonsterSprite` (`frontend/src/components/SheetSprite.tsx`). Always pass `--kind monster` for monsters. `tools/spr_to_frames.py` holds the `.spr`/`.act` readers and can dump raw frames (`--stand` dumps only the stand pose's).

## Architecture

### Backend
- `core/config.py` holds `Settings` (pydantic-settings, reads `.env`) **and** `DBBaseModel` (the declarative base). `DEBUG=True` selects `DB_URL_DEV`.
- `models/__all_models.py` must import every model so `metadata.create_all` sees them; `main.py`/`seed_data.py` import it. Add new models there.
- `api/v1/api.py` mounts endpoint routers; endpoints use `Depends(get_session)` from `core/deps.py`.
- Map endpoint (`endpoints/maps.py`) eager-loads places, NPCs, monster spawns and connections, then flattens them with `to_response()` into the dict shape the frontend consumes — keep that shape stable when changing models. `map_places` are the markers drawn over the town map (`maps.town_image`, 4:3; `NULL` = the screen shows an empty square) with the map's name and Safe Zone badge on a small card over its top left corner (`.map-head`, the minimap under it; maps have no cover art; the town maps live directly in `assets/maps/`, and the screen has no picture behind it (`maps.background_image`, from `assets/maps/backgrounds/`, is not shown)) — `kind` area/building/exit, `x`/`y` as fractions of the town image; the town map zooms 1×–3× with the wheel, +/- buttons and drag (`frontend/src/lib/zoom.ts`, pure functions; labels keep their size); NPCs stand in an area (`place_id`) and have a `greeting`; maps have a `zone` (safe/hostile). The seed rewrites places, NPCs and monster spawns (`map_monsters`, from each map's `monsters` list) on every run.
- Walking on the town map (`core/map_grid.py`, `docs/mapas-e-navegacao.md`): maps are drawn from the client's map files by `tools/render_ro_map.py` (image in `assets/maps/`, stage size, spawn and walkable tiles in `core/maps_data/`; `--floor` adds ground; zoom levels grow with the stage width), sent as `grid` by the map endpoint; the client paths over it (`lib/tileWalk.ts`, `components/useWalker.ts`, `MapWalkLayer.tsx`; the arrow keys walk a tile at a time, `components/useArrowKeys.ts`). The position inside a map is kept in the browser only. The seed's maps are `novice_island` (where characters start, with the Sailor), `izlude` (the port city, reached by boat: `core/ports.py`, 900z, free way back), `novice_academy_1f` (the academy, north of the island; the Hostess stands behind its counter) and the two hunting grounds, `training_field` (reached from the 1F pulpit) and `training_field_2` (from the first one); their images come from exported 3D sceneries through `tools/render_scene.py`. Izlude also has a minimap (`--minimap`, `grid.minimap`, `components/MiniMap.tsx`). The routes are small buttons over the map, under the zoom ones; choosing one walks there and travels.
- Inventory (`endpoints/inventory.py`, `core/inventory_rules.py`, `docs/inventario.md`): `items` is the item catalogue (`ITEMS` in the seed: name, `type` — `Item`, `Misc` or `Card`, one bag tab each (Equips for equipment types) —, description, `drop_rate` in percent, `icon`/`collection` images in `assets/items/<id>/`, except every card — id ending in `_card` — which shares `assets/items/cards/`), `character_items` holds each carried item with its `slot` — `bag_0`..`bag_159` (four 8×5 tabs: Equips, Item, Misc, Cards, 40 slots each) or an equipment slot (`head`, `armor`, `right_hand`, `left_hand`, `garment`, `shoes`, `accessory_1`, `accessory_2`); `POST /characters/{id}/inventory/move` moves or swaps, and equipment slots only take a matching item `type`. Characters start with an empty bag and no equipment; the `novice_knife` comes from the Weapon Maintainer's step of First Steps (`gives_weapon` in `core/dialogues.py`). Swordmen and Mages are given their starting weapon (`core/starter.py`: 0z, never sold or destroyed — `ItemModel.permanent` —, class-locked via `items.job`). A hunt needs a usable weapon in a hand (`409 Equip a weapon first`); `CharacterModel.armed` (in the character response) disables the map's Hunt button with a "No weapon equipped" note, and the map refetches the character on mount. Drops: `monster_drops` links monsters to items (`drops` list in `MONSTERS`); on a victory `battle-result` rolls each killed monster's drops (`core/drop_rules.py`, every card at `CARD_DROP_RATE` 1%) and `core/inventory.give_item` stacks Misc items in the bag, returning `drops`/`drops_lost`.
- Equipment (`core/equipment.py`): bonuses looked up by item id (`BONUSES`, in `character.gear_bonus`), the Novice's first set (`NOVICE_GEAR`, handed over with the knife). A head item with sheets in `assets/sprites/characters/<gender>/headgear/<item id>_<gender>/` is drawn on the character (`sheet = body+head+headgear`).
- Wiki (`/wiki`, `pages/Wiki.tsx`, `core/wiki.py`, `GET /game/wiki`, `docs/wiki.md`): for now the classes, each with its text, a male and a female sprite (fixed heads, `HEADS`) and its skills.
- NPC dialogues and quests (`core/dialogues.py`, `core/quests.py`, `endpoints/quests.py`, `docs/quests.md`): lines by (map id, NPC name), art in `assets/npcs/art/`; the map marks those NPCs with `dialogue`, `dialogs/NpcDialogue.tsx` shows them, reaching the end starts the quest or moves it to its next step (`steps` in `core/quests.py`) (`characters.quests`, in the character as `quest_log`), listed on `/quests` (details, pin — pinned titles show on the left of the map —, give up). No objectives or rewards yet.
- Attributes (`core/attributes.py`, `docs/atributos.md`): six base values (`characters.stat_*`, 3 points per level, `PUT /characters/{id}/attributes`) from which max HP (not stored), attack, defense, hit, flee, critical, ASPD etc. are derived. A skill's `damage` is a percent of the attack; monsters have no base attributes: each combat value is its own column (`MONSTER_STATS`), edited in the panel.
- Level ups refill the character's HP (`core/settlement.py`); the base AP a hero starts each turn with is `core/attributes.base_ap` (the class's `max_ap` + 1 per 10 levels, `CharacterModel.base_ap`). Every finished hunt (and Leave) is saved in `battle_records` (`core/battle_history.py`, last 10 per character, `GET /characters/{id}/battles`, `docs/historico-de-batalhas.md`); `main.py`'s lifespan runs `create_all` so that table appears on existing databases. The map's monsters carry a `details` dict (combat values) for the Details pop up.
- HP is persistent (`core/rest.py`): battles save the hero's damage, a hunt needs HP > 0, and a seated character (`POST`/`DELETE /characters/{id}/sit`) recovers its HP Regen (base 2) per 5 s, computed on read from `sitting_since` (travel, sailing and hunting stand up). `core/migrations.py` adds the newer `characters` columns at startup.
- Inn (`core/inn.py`): the Chambermaid's bed (`POST /characters/{id}/sleep`, 50z, full HP, sitting); `grid.beds` are non-walkable tile positions (fractions allowed) the client places the character on, and it steps off them when told to walk.
- No admin UI or migrations: new game data goes into `seed_data.py`; schema changes require deleting `ragnarokcs.db` and reseeding.

### Frontend (`frontend/src/`)
- Routes (`App.tsx`, React Router, pages lazy-loaded): `/`, `/characters`, `/characters/new`, `/profile`, `/skills`, `/party`, `/inventory`, `/battles` (Battle History: list of the last 10 hunts + details and log), `/map/:mapId`, `/battle/:battleId`. `api/client.ts` (fetch, `ApiError`, retries on network errors) and `api/endpoints.ts` wrap the API; `state/session.tsx` keeps the chosen character (id in localStorage `rcs_character_id`, refetched on load; every server answer replaces the local copy).
- "In the area" (NPC cards) exists only in buildings (maps with a parent); outdoors the NPCs are only on the map. The player's card, with HP, is the sidebar's (on phones it opens the page). **Sit** and **Info** (the map's monsters: chance and Details) are in the map's lower right corner. Each way to another map has an animated warp portal (`components/WarpPortal.tsx`); clicking it walks there and travels. Monsters stand on the map in groups (`components/MapMonsters.tsx`; `passive` ones stand still): clicking any monster of a group shows **Hunt** over it. There is no travel time: the character walks to the way out and `POST /characters/{id}/travel` moves it at once (`core/travel.py` only checks the route; `map_places.travel_seconds` is unused). Vendors open `TradeDialog` (`inventory/sell`), the Sailor opens `PortDialog` (`/ports`, `/ports/sail`).
- `pages/Inventory.tsx`: bag grid + equipment slots around the `stand_s` sprite; custom pointer-event drag (mouse and touch) with an optimistic swap that the backend's answer replaces; the layout comes from `GET /game/config`. Click selects, right click / Details opens `ItemDetailsDialog`, Destroy asks for confirmation (`ItemDialogs.tsx`).
- `styles/global.css` holds the whole theme: flat cards, thin borders, one accent. The typeface is Cinzel, served from `src/assets/fonts/` (OFL); canvas text names it too (`BattleBoard.tsx`). Light and dark are the same CSS tokens with other values, chosen by `<html data-theme>` (set before the first paint by the script in `index.html`, switched by `lib/theme.ts`, saved in localStorage `rcs_theme`, defaulting to the system's). Edit tokens there, not inline, and check both themes. Breakpoints at 1100/900/760 px.
- Music (`lib/music.ts`, `docs/musicas.md`): `assets/music/01.mp3` on the title/character pages, the current map's track (`MAP_TRACKS`) everywhere else, looped. The sidebar's **Settings** pop up (`dialogs/SettingsDialog.tsx`) holds theme, sounds, music, their volumes (`lib/audioSettings.ts`, ignored by iOS browsers) and the maps' default zoom (`lib/mapZoom.ts`).
- Menu (`components/Layout.tsx`): grouped sidebar with the character card and Material Icons (`components/MenuIcon.tsx`, SVGs from `@material-design-icons/svg`); open by default from 1000 px, the choice saved in `rcs_sidebar`. Under 760 px it is hidden: a button beside the character card opens it over the whole screen, and choosing an option closes it (not shown in battle).

### Battle system
Skill behaviour (area, spells using Magic Attack, ground walls, freeze, self buffs, debuffs, passives) is looked up by name in `backend/core/skills.py` (`docs/skills.md`); the database only holds cost, damage, range and icon (the level 1 values).
Skill levels: 1 point per character level above 1, each skill 0–10 (0 = not learned, not usable; Basic Attack is innate), kept in `characters.skill_levels`, saved by `PUT /characters/{id}/skills` from the `/skills` page; `damage_at`/`bonus_at` scale them, and the hero's battle skill dict carries `damage`, `bonus` and `level`.

The battle is **server-authoritative** (`backend/core/battle_engine.py`, registry `BATTLES` in memory, TTL 2 h, max 500, single process). The server rolls 3–6 groups per map (`core/spots.py`, in memory: random place, 1–6 monsters weighted by `spawn_rate`, plus one per fighting companion; `GET /maps/{id}/spots?character_id=`). A group's Hunt button calls `POST /api/v1/battles/` with `spot_id` (`endpoints/battles.py`; the character must be on that map), the server fights exactly that group (won = the group is replaced; lost or left = it stays; arriving on a map by travel or boat rerolls all its groups) and returns `{events: [], state}`. The hero then sends `move`, `attack`, `end-turn`, `timeout`; each answer is `{events, state}` (events: `move`, `attack`, `turn`, `end`, each with its `log` lines). The client animates the events and then adopts `state`, which also lists `reachable` tiles (with paths) and `attack_tiles` per skill, so the client needs no rules. The turn deadline is `now + 30 s + animation_seconds(events)` (walk 0.35 s/tile, 0.7 s pause per monster action); `timeout` is accepted only after the deadline + `TURN_GRACE` (1.5 s). The hunt ends on victory (all monsters dead) or defeat (hero dead); Leave (`DELETE /battles/{id}`) pays nothing.
- `POST /battles/{id}/finish` (once) settles via `core/settlement.py` from the server's own kills: victory pays EXP (`core/exp_rule.py`, `docs/regra-de-experiencia.md`), level-ups (`core/level_progression.py`, `characters.exp` is the TOTAL EXP) and drops (`core/drop_rules.py`, `core/inventory.give_item`); defeat takes 20% of the EXP inside the current level. It returns the report, the character (with `exp_progress`/`exp_needed`), `drops`/`drops_lost`. The old `battle-result` and `PATCH .../place` endpoints no longer exist.
- AP (`battle_engine._refill_ap`, `usable_ap`, `spend_ap`): the hero keeps unspent AP; `ap` + `bonus_ap` never pass `ap_cap` (10, or the base AP when higher). `bonus_ap` is ASPD's extra, shown blue, pays only walking and `skills.BONUS_AP_SKILLS` (Basic Attack) and is spent first. Monsters do not accumulate.
- Party (`core/party.py`, `docs/party.md`, `/party` page): `characters.party` holds up to 4 companion ids; they join the leader's hunts (units `hero`, `hero_2`…, each played on its own turn, own `skill_data`), add one monster each, split the EXP among those standing; drops go to the leader. The map only shows the character in use.
- Monster AI modes (`BEHAVIORS` in `battle_engine.py`: passive, attack_every_turn, approach_and_attack, move_and_attack) must match `AI_MODES` in `admin.py`. Board geometry is `BOARD` (1100×700 stage, 10×10 grid, 96×48 tiles; player column 0, enemies columns 7–9).
- Sounds: `frontend/src/lib/sound.ts` plays `assets/effects/sounds/<who>/<who>_<attack|damage|die|move>.wav` (who = `hero` or the monster's sheet; the hero's attacks instead use `hero/_attack_<weapon>.wav` and, when they land, `hero/_hit_<weapon>.wav`, `weapon` being the equipped weapon's type sent in the hero unit) from `useBattle`'s event playback; a missing file is silent; the board's speaker button mutes (`rcs_sound`).
- Client (`pages/battle/`): `useBattle.ts` (API calls, event animation queue, turn clock, hotkeys: Q/W/E/R/T then A/S/D/F/G = skills 1–10, Space = Turn End), `model.ts` (canvas drawing at 30 fps, 1100×700 logical coordinates scaled by `devicePixelRatio`), an HP bar over each unit's head (`BattleBoard.tsx`; a tap on a monster's bar also targets it, sprites first), `BattleBoard.tsx`, `Panels.tsx`, `BattlePage.tsx`. The turn timer is its own component so it does not redraw the board. On touch, the first tap previews the path and the second walks it. The board has zoom (+/-/reset buttons and two-finger pinch: the canvas widens inside a scrolling window, `ZoomableBoard`). On a screen held upright (up to 1200 px) that window is 60% of the screen's height: the board fills it, cut at the sides, only the player moves the view (drag), and zooming out reaches the whole board. Up to 1200 px (tablets and phones) the board is always the first block and the other panels stack below it; under 760 px the sidebar is hidden and no menu button shows in battle.
