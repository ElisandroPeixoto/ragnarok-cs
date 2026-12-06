import flet as ft
import themes as t
from components.ro_window import ro_window
from components.sidebar import sidebar
from components.zeny_badge import zeny_badge
from components.status_bars import status_bar
from services.map_router_manager import navigate_to_map
from services.session_state import get_current_character
from components.job_sprite import job_sprite
from services.map_thumbnail_selector import map_thumbnail_selector
from pages.battle_page import CONTENT_WIDTH as BATTLE_CONTENT_WIDTH
from typing import cast


def exp_bar(character: dict):
    """EXP inside the current level over what the level asks for (the backend computes both); full at max level."""
    needed = character.get("exp_needed", 0)
    if not needed:
        return status_bar("EXP", 1, 1, t.EXP_BAR_COLOR, text="MAX")
    return status_bar("EXP", character.get("exp_progress", 0), needed, t.EXP_BAR_COLOR)


def character_card(character: dict):
    return ro_window(width=260, title="Character", icon=ft.Icons.PERSON, padding=20, fill_height=True,
                        content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                          spacing=10,
                                          controls=[job_sprite(character["job"], height=190),
                                                    ft.Text(character["name"], size=22, font_family=t.FONT, color=t.NORMAL_TEXT, weight=ft.FontWeight.BOLD),
                                                    ft.Text(character["job"], size=15, font_family=t.FONT, color=t.TITLE_TEXT),
                                                    ft.Container(height=8),
                                                    ft.Text(f"Level: {character['level']}", size=13, color=t.NORMAL_TEXT, font_family=t.FONT),
                                                    ft.Text(f"Job: {character['job']}", size=13, color=t.NORMAL_TEXT, font_family=t.FONT),
                                                    ft.Container(height=4),
                                                    status_bar("HP", character["hp"], character["max_hp"], t.HP_BAR_COLOR),
                                                    exp_bar(character)]))

def current_place_card(character: dict, thumbnail: str | None):
    return ro_window(title="Current Place", icon=ft.Icons.PLACE, padding=16,
                        content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                       spacing=16,
                                       controls=[ft.Container(width=90,
                                                              height=60,
                                                              border_radius=4,
                                                              bgcolor=t.PLACEHOLDER_BACKGROUND_COLOR,
                                                              image=ft.DecorationImage(src=thumbnail, fit=ft.BoxFit.CONTAIN) if thumbnail else None,
                                                              ),
                                                 ft.Column(spacing=2,
                                                           controls=[ft.Text("Current Place:", size=13, color=t.MUTED_TEXT, font_family=t.FONT),
                                                                     ft.Text(character["current_map"], size=18, font_family=t.FONT, color=t.NORMAL_TEXT, weight=ft.FontWeight.BOLD)]),
                                                 ft.Container(expand=True),
                                                 ft.Button(content=ft.Text("Enter", font_family=t.FONT, weight=ft.FontWeight.BOLD, size=14),
                                                           bgcolor=t.BUTTON_PRIMARY,
                                                           color=t.BUTTON_TEXT,
                                                           width=110,
                                                           on_click=lambda e: navigate_to_map(character["current_map_id"]))]
                                       ))

def info_panel(title: str):
    """Empty window with only its title (the content comes later)."""
    return ro_window(ft.Container(), expand=True, title=title, icon=ft.Icons.INFO_OUTLINE, padding=20)


def skills_panel():
    return ro_window(ft.Container(), height=260, title="Skills", icon=ft.Icons.FLASH_ON)


@ft.component
def profile_page():
    character = get_current_character()
    collapsed, set_collapsed = ft.use_state(True)
    thumbnail, set_thumbnail = ft.use_state(cast("str | None", None))

    def on_mount():
        async def fetch_thumbnail():
            if character:
                set_thumbnail(await map_thumbnail_selector(character["current_map_id"]))

        ft.context.page.run_task(fetch_thumbnail)
        return None

    ft.use_effect(on_mount, [])


    if character is None:
        return ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            bgcolor=t.BACKGROUND_OPACITY,
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("No character selected", color=t.NORMAL_TEXT, font_family=t.FONT),
                    ft.Button(content=ft.Text("Back to Character Selection", font_family=t.FONT),
                              on_click=lambda e: ft.context.page.navigate("/char_selection")),
                ],
            ),
        )

    def toggle_sidebar(e):
        set_collapsed(not collapsed)

    top_bar = ft.Row(alignment=ft.MainAxisAlignment.START,
                     controls=[zeny_badge(character["zeny"])])

    stats_row = ft.Row(spacing=16,
                       expand=True,
                       controls=[info_panel("Attributes"), info_panel("Status")])

    right_column = ft.Column(expand=True,
                             spacing=16,
                             controls=[current_place_card(character, thumbnail), stats_row])

    top_row = ft.Row(vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                     spacing=16,
                     height=560,
                     controls=[character_card(character), right_column])

    # the content has a maximum width and stays centered, like the map screen; narrower windows shrink it
    main_content = ft.Column(expand=True,
                             scroll=ft.ScrollMode.AUTO,
                             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                             controls=[ft.Container(width=BATTLE_CONTENT_WIDTH,
                                                    content=ft.Column(spacing=16,
                                                                      controls=[top_bar, top_row, skills_panel()]))])

    return ft.Container(expand=True,
                        bgcolor=t.BACKGROUND_OPACITY,
                        content=ft.Row(
                            expand=True,
                            spacing=0,
                            vertical_alignment=ft.CrossAxisAlignment.START,
                            controls=[sidebar(collapsed, toggle_sidebar),
                                      ft.Container(expand=True, padding=24, content=main_content)]
                        ))
