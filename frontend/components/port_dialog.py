import flet as ft
import themes as t
from components.zeny_badge import format_zeny

BOAT_IMAGE = "objects/boat.jpg"
BOAT_SIZE = 200   # the boat is drawn once, beside the destinations

# Where the Sailor sails. "map_id" is the destination's map; None = the city is not built yet, so the trip is not
# available (the option and its price are already shown). Set the map_id when the city is added to the seed.
DESTINATIONS = [
    {"name": "Izlude", "cost": 900, "map_id": None},
    {"name": "Alberta", "cost": 1500, "map_id": None},
]


def text(value: str, size: float = 13, color: str = t.NORMAL_TEXT, **kwargs) -> ft.Text:
    return ft.Text(value, size=size, color=color, font_family=t.FONT, **kwargs)


def destination_card(destination: dict, zeny: int, on_sail):
    """One destination: its name, the fare and the Sail button (faded while the city is not open)."""
    open_now = destination["map_id"] is not None
    can_pay = zeny >= destination["cost"]
    return ft.Container(
        width=300, padding=ft.Padding.symmetric(horizontal=14, vertical=10), border_radius=6, bgcolor=t.INNER_CARD_BG,
        border=ft.Border.all(1.5, t.CARD_BORDER),
        content=ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Column(expand=True, spacing=4, controls=[
                text(destination["name"], 20, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
                ft.Row(spacing=6, controls=[
                    ft.Image(src="icons/zeny.png", width=14, height=16),
                    text(format_zeny(destination["cost"]), 15, t.MAP_LEVEL_TEXT if can_pay else t.DEFEAT_TEXT,
                         weight=ft.FontWeight.BOLD)]),
            ]),
            ft.Button(content=text("SAIL", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_PRIMARY,
                      disabled=not open_now or not can_pay, opacity=1 if open_now and can_pay else 0.5,
                      tooltip="Coming soon" if not open_now else (None if can_pay else "Not enough zeny"),
                      on_click=lambda e: on_sail(destination)),
        ]))


def port_dialog(sailor: dict, zeny: int, on_close, on_sail=lambda destination: None):
    """Pop up opened by talking to the Sailor: the destinations he sails to, each with a boat and its fare."""
    return ft.AlertDialog(
        modal=True, bgcolor=t.PANEL_BG,
        title=text(f"{sailor['name']} - Where to?", 18, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
        content=ft.Column(tight=True, spacing=12, controls=[
            ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                text(sailor.get("greeting", ""), 13, t.MUTED_TEXT),
                text(f"Zeny: {format_zeny(zeny)}", 13, t.MAP_LEVEL_TEXT)]),
            ft.Row(spacing=16, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                ft.Container(width=BOAT_SIZE, height=BOAT_SIZE, border_radius=4,
                             clip_behavior=ft.ClipBehavior.ANTI_ALIAS, border=ft.Border.all(1, t.WINDOW_BORDER),
                             content=ft.Image(src=BOAT_IMAGE, width=BOAT_SIZE, height=BOAT_SIZE, fit=ft.BoxFit.COVER)),
                ft.Column(spacing=10, controls=[destination_card(destination, zeny, on_sail)
                                                for destination in DESTINATIONS]),
            ]),
        ]),
        actions=[ft.Button(content=text("CLOSE", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_SECONDARY, on_click=on_close)],
        actions_alignment=ft.MainAxisAlignment.END,
    )
