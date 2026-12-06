import flet as ft
import themes as t
from services.character_service import CharacterService
from services.api_client import ApiError
from components.job_sprite import job_sprite


@ft.component
def character_creation():

    name_value, set_name_value = ft.use_state("")
    error_message, set_error_message = ft.use_state("")

    def handle_create(e):
        async def create():
            if not name_value.strip():
                set_error_message("Type a name for your character.")
                return
            set_error_message("")
            try:
                await CharacterService.create_character(name_value)
                ft.context.page.navigate("/char_selection")
            except ApiError as error:
                print(f"Failed to create character: {error.detail}")
                set_error_message(f"The server refused it ({error.status_code}). Try again.")
            except Exception as error:   # timeout, backend asleep or unreachable
                print(f"Failed to create character: {error!r}")
                set_error_message("Could not reach the server. Wait a moment and try again.")

        ft.context.page.run_task(create)


    title = ft.Text(
        "Character Creation",
        size=32,
        weight=ft.FontWeight.BOLD,
        font_family=t.FONT,
        color=t.TITLE_TEXT,
    )

    character_preview = ft.Container(
        width=140,
        height=200,
        bgcolor=t.PLACEHOLDER_BACKGROUND_COLOR,
        border=ft.Border.all(1, t.BUTTON_PRIMARY),
        border_radius=4,
        alignment=ft.Alignment.CENTER,
        content=job_sprite("Novice", height=133),
    )

    name_label = ft.Text(
        "Name:",
        size=16,
        font_family=t.FONT,
        color=t.TITLE_TEXT,
    )

    name_field = ft.TextField(
        value=name_value,
        on_change=lambda e: set_name_value(e.control.value),
        width=200,
        height=32,
        bgcolor=t.CARD_BG,
        border_color=t.BUTTON_PRIMARY,
        color=t.NORMAL_TEXT,
        text_size=14,
        content_padding=8,
    )

    create_button = ft.Button(
        content=ft.Text(
            "Create",
            font_family=t.FONT,
            weight=ft.FontWeight.BOLD,
            size=14,
        ),
        bgcolor=t.BUTTON_SECONDARY,
        color=t.BUTTON_TEXT,
        width=140,
        height=44,
        on_click=handle_create,
    )

    return_button = ft.Button(
        content=ft.Text(
            "Back",
            font_family=t.FONT,
            weight=ft.FontWeight.BOLD,
            size=14,
        ),
        bgcolor=t.BUTTON_PRIMARY,
        color=t.BUTTON_TEXT,
        width=140,
        height=44,
        on_click=lambda e: ft.context.page.navigate("/char_selection"),
    )

    page_content = ft.Column(
        controls=[
            title,
            ft.Container(height=120),  # Spacer
            character_preview,
            ft.Container(height=20),  # Spacer
            name_label,
            name_field,
            ft.Text(error_message, size=13, font_family=t.FONT, color=ft.Colors.RED_700, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),  # Spacer
            ft.Row(controls=[create_button, return_button],
                   alignment=ft.MainAxisAlignment.CENTER),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=8,
    )

    background_layer = ft.Container(
        expand=True,
        opacity=0.4,
        image=ft.DecorationImage(
            src="background.png",
            fit=ft.BoxFit.COVER,
        ),
    )

    foreground_layer = ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        content=page_content,
    )

    return ft.Container(
        expand=True,
        bgcolor=t.BACKGROUND_OPACITY,
        content=ft.Stack(
            controls=[background_layer, foreground_layer],
            expand=True,
        ),
    )