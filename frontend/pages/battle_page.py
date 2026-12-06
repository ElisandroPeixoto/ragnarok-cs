import asyncio
import flet as ft
import themes as t
from services.battle_state import BattleState
from services.battle_log import LogEntry
from services.battle_ai import iter_ai_turn
from services.battle_animation import walk_remaining
from components.battle_board import battle_board
from components.unit_card import units_panel
from components.skills_panel import skills_panel, SKILL_KEYS
from components.battle_log_panel import battle_log_panel
from components.turn_panel import turn_panel
from services.battle_geometry import BoardConfig
from services.map_router_manager import navigate_back_from_battle
from services.session_state import get_battle_setup, get_current_character, set_current_character, set_battle_result
from services.character_service import CharacterService
from services.api_client import ApiError
from components.sidebar import sidebar


board_config = BoardConfig()


BOARD_WIDTH, BOARD_HEIGHT = 1100, 700
LEFT_WIDTH = 330
RIGHT_PANEL_WIDTH = 300
BOTTOM_HEIGHT = 200
GAP = 16
CONTENT_WIDTH = LEFT_WIDTH + GAP + BOARD_WIDTH

# phone in portrait: below this page width the battle uses one column, with the board scaled to the screen width
MOBILE_MAX_WIDTH = 760
MOBILE_PADDING = 8
MOBILE_GAP = 8
MOBILE_TURN_HEIGHT = 160
MOBILE_SKILLS_HEIGHT = 150
MOBILE_UNITS_HEIGHT = 260
MOBILE_LOG_HEIGHT = 180

END_DELAY = 2.0               # seconds between the last hit and going back to the map
ENEMY_ACTION_DELAY = 0.7      # seconds between the monster's actions (so the player can follow them)
TICK_INTERVAL = 0.25          # the loop wakes up 4x per second; the turn clock ticks once per second
ANIM_INTERVAL = 1 / 12      # ~12 board redraws per second (only the board, not the whole page)


def page_background(setup: dict, content: ft.Control) -> ft.Control:
    """The page's solid color with the picture of the map the hunt started from (faded) behind the content."""
    background = setup.get("background_image")
    layer = ft.Container(expand=True, opacity=0.4,
                         image=ft.DecorationImage(src=background, fit=ft.BoxFit.COVER) if background else None)
    return ft.Container(expand=True, bgcolor=t.PAGE_BACKGROUND_COLOR,
                        content=ft.Stack(expand=True, controls=[layer, content]))


@ft.component
def battle_page():
    setup = get_battle_setup()
    if setup is None:  # route opened without going through the Hunt button
        return ft.Container(
            expand=True, bgcolor=t.PAGE_BACKGROUND_COLOR, alignment=ft.Alignment.CENTER,
            content=ft.Text("No battle in progress", color=t.NORMAL_TEXT, font_family=t.FONT),
        )
    return battle_screen(setup)


@ft.component
def battle_screen(setup: dict):
    # lambda: create it (and roll the positions) only on the first render, not on every re-render
    state, _ = ft.use_state(lambda: BattleState(
        setup["units"], setup["skills"], board_config, setup["monsters"]))
    _, set_tick = ft.use_state(0)
    selected_skill, set_selected_skill = ft.use_state(None)
    collapsed, set_collapsed = ft.use_state(True)
    page_width, set_page_width = ft.use_state(ft.context.page.width or 0)

    def watch_page_width():
        """Re-renders when the window (or the phone's browser) changes size or turns, to pick the layout."""
        page = ft.context.page

        def on_resize(e):
            set_page_width(e.width)

        page.on_resize = on_resize
        set_page_width(page.width or 0)

        def cleanup():
            if page.on_resize is on_resize:
                page.on_resize = None
        return cleanup

    ft.use_effect(watch_page_width, [])

    def refresh(clear_skill: bool = False):
        """Call after ANY state change: re-renders the page."""
        if clear_skill:
            set_selected_skill(None)
        state.version += 1
        set_tick(state.version)

    async def finish_battle():
        """The hero won or died: reports it to the backend (which pays or takes EXP), stores the result for the
        pop up and goes back to the map. Leaving by the button never gets here: it costs and pays nothing."""
        await asyncio.sleep(END_DELAY)   # let the last hit and the death animation play
        character, victory = get_current_character(), state.winner == "victory"
        level_before = character["level"] if character else None
        outcome = {"exp_gained": 0, "exp_lost": 0, "drops": [], "drops_lost": []}
        if character is not None:
            try:
                outcome = await CharacterService.send_battle_result(character["id"], victory, state.kills)
                set_current_character(outcome["character"])
            except ApiError as error:
                print(f"Failed to save the battle result: {error.detail}")
        new_level = outcome["character"]["level"] if "character" in outcome else level_before
        report = state.damage_report()
        set_battle_result({
            "victory": victory,
            "damage_dealt": sum(entry["damage"] for entry in report),
            "monsters": report,
            "damage_taken": state.damage_taken,
            "exp_gained": outcome["exp_gained"],
            "exp_lost": outcome["exp_lost"],
            "drops": outcome.get("drops", []),
            "drops_lost": outcome.get("drops_lost", []),
            "level_up": new_level if level_before and new_level > level_before else None,
        })
        state.closed = True
        navigate_back_from_battle()

    # ---------- STEP 11: turn loop (timer + monster turn) ----------
    def on_mount():
        async def turn_loop():
            elapsed = 0.0
            while not state.closed and state.winner is None:
                if state.current_unit()["team"] == "enemy":
                    state.input_locked = True
                    refresh(clear_skill=True)
                    await asyncio.sleep(ENEMY_ACTION_DELAY)
                    unit = state.current_unit()
                    for _ in iter_ai_turn(state, state.current_unit_id):
                        refresh()
                        # if it walked, only act again after reaching the destination
                        await asyncio.sleep(walk_remaining(unit) + ENEMY_ACTION_DELAY)
                    if state.closed:
                        break
                    state.end_turn()
                    state.input_locked = False
                    elapsed = 0.0
                    refresh()
                else:
                    await asyncio.sleep(TICK_INTERVAL)
                    elapsed += TICK_INTERVAL
                    if elapsed >= 1.0 and not state.closed:
                        elapsed = 0.0
                        if state.tick():                  # time ran out: the turn passed on its own
                            refresh(clear_skill=True)
                        elif state.clock_tick is not None:
                            state.clock_tick()        # only the clock box: a full re-render would stall the board
                        else:
                            refresh()

        async def anim_loop():
            while not state.closed:  # keeps going after a winner so the "dead" clip can finish
                await asyncio.sleep(ANIM_INTERVAL)
                if state.winner is not None and not state.finishing:
                    state.finishing = True
                    ft.context.page.run_task(finish_battle)
                # animation frames redraw only the board; the rest of the page re-renders when something changes
                if state.board_tick is not None:
                    state.board_tick()

        ft.context.page.run_task(turn_loop)
        ft.context.page.run_task(anim_loop)


    def on_unmount():
        state.closed = True       # stops the loops when the screen is left
        ft.context.page.on_keyboard_event = None

    ft.use_effect(on_mount, [], cleanup=on_unmount)

    # ---------- handlers ----------
    def player_can_act() -> bool:
        return (state.winner is None and not state.input_locked
                and state.current_unit()["team"] == "player"
                and walk_remaining(state.current_unit()) == 0)

    def handle_select_skill(name: str):
        if not player_can_act():
            return
        if state.current_unit()["ap"] < state.skills[name]["ap_cost"]:
            return
        set_selected_skill(None if selected_skill == name else name)

    def handle_key(event: ft.KeyboardEvent):
        """Q/W/E/R/T select the hero's 1st..5th skill (pressing it again deselects), Space ends the turn."""
        if event.ctrl or event.alt or event.meta or event.shift:
            return
        if event.key in (" ", "Space"):     # space = Turn End button
            handle_end_turn(None)
            return
        key = event.key.upper()
        skills = state.units["hero"]["skills"]
        if key in SKILL_KEYS and SKILL_KEYS.index(key) < len(skills):
            handle_select_skill(skills[SKILL_KEYS.index(key)])

    ft.context.page.on_keyboard_event = handle_key   # re-bound each render so it sees the current selected_skill

    def handle_end_turn(e):
        if not player_can_act():
            return
        state.end_turn()
        refresh(clear_skill=True)

    def handle_leave(e):
        if state.finishing:   # the battle already ended and is going back to the map by itself
            return
        state.closed = True   # leaving costs and pays nothing: no result is reported
        navigate_back_from_battle()

    def mobile_layout(width: float):
        """Portrait phone: no sidebar; the board fills the width, then Turn, Skills, Units and Log stacked."""
        content_width = width - 2 * MOBILE_PADDING
        scale = min(1.0, content_width / BOARD_WIDTH)
        return page_background(setup, ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Container(
                    width=content_width,
                    padding=ft.Padding.symmetric(vertical=MOBILE_PADDING),
                    content=ft.Column(spacing=MOBILE_GAP, controls=[
                        battle_board(state, state.version, selected_skill, refresh, scale),
                        turn_panel(state, handle_end_turn, handle_leave, content_width, MOBILE_TURN_HEIGHT),
                        skills_panel(state, selected_skill, handle_select_skill, content_width, MOBILE_SKILLS_HEIGHT),
                        units_panel(state, content_width, MOBILE_UNITS_HEIGHT),
                        battle_log_panel(state.log.entries, content_width, MOBILE_LOG_HEIGHT),
                    ]),
                )],
        ))

    # ---------- layout ----------
    if page_width and page_width < MOBILE_MAX_WIDTH:
        return mobile_layout(page_width)

    log_width = CONTENT_WIDTH - LEFT_WIDTH - RIGHT_PANEL_WIDTH - 2 * GAP

    top_row = ft.Row(
        spacing=GAP,
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            units_panel(state, LEFT_WIDTH, BOARD_HEIGHT),
            battle_board(state, state.version, selected_skill, refresh),
        ],
    )

    bottom_row = ft.Row(
        spacing=GAP,
        vertical_alignment=ft.CrossAxisAlignment.START,
        controls=[
            skills_panel(state, selected_skill, handle_select_skill, LEFT_WIDTH, BOTTOM_HEIGHT),
            battle_log_panel(state.log.entries, log_width, BOTTOM_HEIGHT),
            turn_panel(state, handle_end_turn, handle_leave, RIGHT_PANEL_WIDTH, BOTTOM_HEIGHT),
        ],
    )

    battle_area = ft.Container(
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    width=CONTENT_WIDTH,
                    padding=ft.Padding.symmetric(vertical=16),
                    content=ft.Column(spacing=GAP, controls=[top_row, bottom_row]),
                ),
            ],
        ),
    )

    return page_background(setup, ft.Row(
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                sidebar(collapsed, lambda e: set_collapsed(not collapsed)),
                battle_area,
            ],
    ))
