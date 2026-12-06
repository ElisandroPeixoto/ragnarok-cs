# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Ragnarok Chaos Saga: a Ragnarok Online–themed desktop RPG. Two Python processes:

- `backend/` — FastAPI + async SQLAlchemy (SQLite via aiosqlite), serves `/api/v1/characters` and `/api/v1/maps` on port **8001**.
- `frontend/` — Flet 0.86 desktop app (declarative `@ft.component` / `ft.use_state` style with `ft.Router`), talks to the backend over httpx.
- `management/` — React 18 + Vite admin panel (port 5173, light theme) that edits the game data through `/api/v1/admin` (`backend/api/v1/endpoints/admin.py`, no auth): characters, monsters (sprite sheet, combat mode from `AI_MODES` — keep it in sync with `frontend/services/battle_ai.py` `BEHAVIORS` —, stats, drops), classes, items (drop rate) and sprite sheets (preview + base64 upload into `assets/sprites/<group>/<name>/`). Vite proxies `/api` and `/assets` to the backend, which serves `assets/` as static files. `seed_data.py` overwrites monsters/jobs/items/drops on every run, undoing panel edits. See `docs/gerenciamento.md`.

There is no test suite, linter config, or build step. Comments and docstrings are written in English. Hosted deploy (Render + Supabase, `render.yaml`, `requirements-api.txt`/`requirements-web.txt`, `DATABASE_URL`, `ADMIN_TOKEN`, `RCS_API_URL`): see `docs/deploy.md`. Detailed, human-oriented docs (in Portuguese) live in `docs/`; keep them in sync when changing behavior they describe.

## Commands

Management panel (from the repo root; starts the backend if needed, runs `npm install` the first time, opens http://localhost:5173):

```powershell
.\scripts\management.ps1
```

`requirements.txt` is UTF-16 encoded (pip handles it). The `tools/` scripts additionally need Pillow and numpy, which are not listed.

Both apps use imports relative to their own folder (`from core.config import ...`, `from services.x import ...`), so run them **from inside that folder**:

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
cd frontend && python main.py       # Flet desktop window; assets served from ../assets
```

Start the backend **before** the frontend: `frontend/routes.py` calls `MapService.get_map_ids_sync()` at import time to register one `/map/<map_id>` route per map; if the backend is down, no map routes exist (it silently returns `[]`).

Sprite pipeline (RO `.spr`/`.act` sources live in the git-ignored `art_source/`):

```bash
python tools/ro_to_sheet.py art_source/novice novice --head art_source/novice_head --weapon art_source/weapon --preview preview.png
```

Outputs `assets/sprites/characters/<name>/` (players) or `assets/sprites/monsters/<name>/` (monsters) with `<name>_sheet.png` + `<name>.json`: frame size, anchor = feet position, and `clips` keyed `<anim>_<facing>` (combat clips on se/sw/nw/ne; players also get `stand_s`, the front-facing out-of-combat pose with head turns), each with a `box` of its drawn area. The battle uses `idle_*` etc.; character selection/creation/profile use `stand_s` via `components/job_sprite.py`, falling back to a GIF in `services/sprite_selector.py` for jobs without a sheet. Monsters have no GIF: `components/sheet_sprite.py` `monster_sprite` loops their `idle_sw` clip on map cards and battle unit cards. Always pass `--kind monster` for monsters. `tools/spr_to_frames.py` holds the `.spr`/`.act` readers and can dump raw frames (`--stand` dumps only the stand pose's).

## Architecture

### Backend
- `core/config.py` holds `Settings` (pydantic-settings, reads `.env`) **and** `DBBaseModel` (the declarative base). `DEBUG=True` selects `DB_URL_DEV`.
- `models/__all_models.py` must import every model so `metadata.create_all` sees them; `main.py`/`create_tables.py`/`seed_data.py` import it. Add new models there.
- `api/v1/api.py` mounts endpoint routers; endpoints use `Depends(get_session)` from `core/deps.py`.
- Map endpoint (`endpoints/maps.py`) eager-loads places, NPCs, monster spawns and connections, then flattens them with `to_response()` into the dict shape the frontend consumes — keep that shape stable when changing models. `map_places` are the markers drawn over the town map (`maps.town_image`, 4:3; `NULL` = the screen shows an empty square) below a title card with the map's name (maps have no cover art; the town maps live directly in `assets/maps/`, and the screen's faded background is `maps.background_image` from `assets/maps/backgrounds/`; the "Monsters nearby" card sits under the town map) — `kind` area/building/exit, `x`/`y` as fractions of the town image; the town map zooms 1×–3× with the wheel, +/- buttons and drag (`services/map_zoom.py`, pure functions; labels keep their size); NPCs stand in an area (`place_id`) and have a `greeting`; maps have a `zone` (safe/hostile). The seed rewrites places, NPCs and monster spawns (`map_monsters`, from each map's `monsters` list) on every run.
- Inventory (`endpoints/inventory.py`, `core/inventory_rules.py`, `docs/inventario.md`): `items` is the item catalogue (`ITEMS` in the seed: name, `type` — `Item`, `Misc` or `Card`, one bag tab each (Equips for equipment types) —, description, `drop_rate` in percent, `icon`/`collection` images in `assets/items/<id>/`, except every card — id ending in `_card` — which shares `assets/items/cards/`), `character_items` holds each carried item with its `slot` — `bag_0`..`bag_159` (four 8×5 tabs: Equips, Item, Misc, Cards, 40 slots each) or an equipment slot (`head`, `armor`, `right_hand`, `left_hand`, `garment`, `shoes`, `accessory_1`, `accessory_2`); `POST /characters/{id}/inventory/move` moves or swaps, and equipment slots only take a matching item `type`. Characters start with an empty bag. Drops: `monster_drops` links monsters to items (`drops` list in `MONSTERS`); on a victory `battle-result` rolls each killed monster's drops (`core/drop_rules.py`, every card at `CARD_DROP_RATE` 1%) and `core/inventory.give_item` stacks Misc items in the bag, returning `drops`/`drops_lost`.
- No admin UI or migrations: new game data goes into `seed_data.py`; schema changes require deleting `ragnarokcs.db` and reseeding.

### Frontend
- `main.py` → `ft.Router(routes)`; `routes.py` wraps each page component in a `ft.View` via `view_wrapper`. Navigation uses `ft.context.page.navigate(route)`; helpers live in `services/map_router_manager.py`.
- The map screen's "In the area" always starts with `player_card` (the player's `stand_s` Idle sprite, name, class in grey and action buttons), followed by the area chips and NPC cards. Travelling between maps has no pop up: a route's arrow sets the screen's `trip` state, the card switches to the `walk_se` clip and enables **Stop**, and `map_router_manager.walk_to` waits `TRAVEL_SECONDS` (5) on an `asyncio.Event` before saving the new place and opening the map; Stop (or leaving the screen) sets the event and nothing is saved. Buildings use the instant `change_place`.
- `pages/inventory_page.py` (`/inventory`, the sidebar's Inventory button): bag grid on the left, equipment slots around the `stand_s` sprite on the right; every item is an `ft.Draggable` inside an `ft.DragTarget` slot. A drop moves locally first (`inventory_service.move_entries`, which mirrors the backend's slot rule) and then saves; the backend's answer replaces the local state. Each item sits in an `ft.GestureDetector`: a click selects it (by entry id) and a right click opens `components/item_details_dialog.py`; the icon-only Details button under the bag opens the selected item, and the icon-only Destroy button next to it asks for confirmation (`components/destroy_item_dialog.py`) and then deletes the whole pile (`DELETE /characters/{id}/inventory/{entry_id}`).
- `services/session_state.py` is a module-level global store (current character, route to return to after battle).
- `services/api_client.py` exposes a shared `api` (`ApiClient`, raises `ApiError`); per-domain wrappers are `CharacterService`, `MapService`.
- `themes.py` holds all colors; `config.ASSETS_DIR` points at the repo-root `assets/`. Asset paths in data/DB are relative to that folder.

### Battle system
Battle runs client-side, but its data comes from the backend. The map's Hunt button calls `POST /api/v1/battles/` (`endpoints/battles.py`) with `character_id` + `map_id`. The backend returns `{"units": {"hero"}, "skills": {...}, "monsters": [unit, ...]}`: the hunt is finite — the backend rolls 1 to 6 monsters (`core/battle_rules.py`), drawn from the map weighted by each monster's `MapMonsterModel.spawn_rate` (repeats allowed) — and ends when the hero kills them all (victory) or dies (defeat); the Leave button ends it with no result. The hero always plays first (`BattleState.turn_order`). Player battle data (sheet, avatar, AP, offsets, skills) lives on `JobModel`, enemy data on `MonsterModel`; skills are `SkillModel` rows linked through `job_skills`/`monster_skills` (`slot` 0 = the AI's main skill). The setup is stored in `session_state` and read by `battle_page`.

- `services/battle_state.py` — `BattleState(units, skills, board, monsters)`: plain-dict units, `state.skills`, turn order, AP, turn timer, winner, `BattleLog`. `place_unit` picks starting tiles (player column 0, enemies columns 7–9, random row); `spawn_monsters` places the hunt's monsters and `begin_round` drops dead ones at the start of a round; `check_battle_end` sets `winner` to `victory` or `defeat`, and `state.kills`/`monster_damage`/`damage_taken` feed the result pop up. Mutated in place; `state.version` is bumped to force re-renders.
- `services/battle_geometry.py` — `BoardConfig` (fixed 1100×700 stage, 10×10 isometric grid, 96×48 tiles) and tile↔pixel conversions.
- `services/battle_actions.py` — validation (`can_attack`, `can_move`) + execution (`perform_*`). Attacks require the target on the same row/column within range. Movement costs 1 AP per tile of the shortest 4-direction path (`find_path`, BFS around blocked tiles and living units); the player clicks a tile (hover previews the path).
- `services/battle_ai.py` — `iter_ai_turn` is a generator yielding after each enemy action so the page can re-render and pause between steps.
- `services/battle_animation.py` — loads sprite-sheet JSON (`get_sheet`, cached) and computes the current frame purely from `unit["anim"]`, `unit["anim_started"]` and `time.monotonic()`. Walking: `start_walk` moves `col`/`row` to the destination immediately and stores `walk_path`; while the `walk` clip plays, `board_position`/`walk_pose` interpolate the drawn position and facing tile by tile. Input and the enemy AI wait on `walk_remaining`. Damage popups: `perform_attack` appends `damage_popup(...)` to `state.damage_popups` (white when the hero hits, red when a monster does) and logs a `kind="attack"` entry; `popup_pose` gives the jump as a pure function of time and `battle_board` draws it above the sprites. EXP: the rule lives only in the backend (`backend/core/exp_rule.py`, see `docs/regra-de-experiencia.md`). When the hero kills a monster, `perform_attack` records it in `state.kills` and logs the monster's `exp_reward` (only for the log: nothing is saved yet). When a winner appears, `battle_page.finish_battle` (started once by `anim_loop`) POSTs `{victory, kills}` to `/characters/{id}/battle-result`, stores the report with `set_battle_result` and goes back to the map, where `map_screen` shows `battle_result_dialog` ("Victory!" gold / "Defeat" red, damage dealt per monster, damage received, EXP, items dropped). Victory pays the EXP of all the monsters; defeat pays nothing and takes 20%; Leave does neither. The backend computes the EXP, level-ups (`backend/core/level_progression.py`, `docs/progressao-de-level.md`: `characters.exp` is the TOTAL EXP and the level derives from it) and the 20% death penalty (only on the EXP inside the current level, so no level is lost), and returns the character with `exp_progress`/`exp_needed` for the profile's EXP bar.
- Skill hotkeys: the hero's 1st–5th skill are bound to Q/W/E/R/T (`skills_panel.SKILL_KEYS`) and Space presses Turn End; `battle_page.handle_key` is assigned to `page.on_keyboard_event` on every render and cleared on unmount.
- `pages/battle_page.py` — owns the `BattleState` via `use_state` and starts two async loops on mount: `turn_loop` (1s turn clock, drives enemy AI, locks input) and `anim_loop` (~12 fps, redraws only the board through `state.board_tick`, which the mounted `battle_board` registers). Both stop when `state.closed` is set on unmount/leave. Any state change must call `refresh()`. Below `MOBILE_MAX_WIDTH` (760 px of `page.width`, tracked through `page.on_resize`) the page switches to `mobile_layout`: no sidebar, one scrolling column with the board shrunk to the screen width by `battle_board(..., scale)` (an `ft.Scale` transform: the stage keeps its 1100×700 coordinates and Flutter maps taps back), then the turn, skills, units and log panels. Only the battle screen is responsive.
