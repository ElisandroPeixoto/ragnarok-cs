import flet as ft
import themes as t
from components.ro_window import ro_window, bevel_decoration
from components.sidebar import sidebar
from components.zeny_badge import zeny_amount
from components.job_sprite import job_sprite
from components.item_details_dialog import item_details_dialog
from components.destroy_item_dialog import destroy_item_dialog
from services.session_state import get_current_character
from services.api_client import ApiError
from services.inventory_service import InventoryService, BAG_ROWS, BAG_COLUMNS, TAB_SIZE, TABS, bag_slot, move_entries
from pages.battle_page import CONTENT_WIDTH
from typing import cast


SLOT_SIZE = 64
SLOT_GAP = 6
PANEL_PADDING = 20
PANEL_GAP = 16
BAG_WIDTH = BAG_COLUMNS * SLOT_SIZE + (BAG_COLUMNS - 1) * SLOT_GAP + 2 * PANEL_PADDING
# the equipment panel takes 80% of the width left beside the bag
EQUIPMENT_WIDTH = round((CONTENT_WIDTH - BAG_WIDTH - PANEL_GAP) * 0.8)
SPRITE_HEIGHT = 190   # same size as the character on the profile (profile_page.character_card)
EQUIP_COLUMN_WIDTH = 110   # each column of equipment slots (slot + label)
SPRITE_BOX_WIDTH = 200
# gap between each column of equipment slots and the sprite: 70% of what an even spread over the panel would give
EQUIP_SPRITE_GAP = round((EQUIPMENT_WIDTH - 2 * PANEL_PADDING - 2 * EQUIP_COLUMN_WIDTH - SPRITE_BOX_WIDTH) / 4 * 0.7)
DRAG_GROUP = "inventory"

# equipment slots around the sprite: (slot, label). The character faces the viewer, so the right hand is on the left
EQUIP_LEFT = [("head", "Head"), ("armor", "Armor"), ("right_hand", "Right Hand"), ("accessory_1", "Accessory 1")]
EQUIP_RIGHT = [("garment", "Garment"), ("shoes", "Shoes"), ("left_hand", "Left Hand"), ("accessory_2", "Accessory 2")]

ICON_SIZE = 38   # item icons are 24x24 pixel art, drawn at ~1.6x


def item_icon(item: dict, size: int):
    if item.get("icon"):
        return ft.Image(src=item["icon"], width=size, height=size, fit=ft.BoxFit.CONTAIN,
                        filter_quality=ft.FilterQuality.NONE)
    return ft.Icon(ft.Icons.INVENTORY_2, size=size, color=t.TITLE_TEXT)


def item_tile(entry: dict, opacity: float = 1.0):
    """The item drawn inside a slot: its icon and, for stacks, the amount in the corner"""
    controls = [ft.Container(width=SLOT_SIZE, height=SLOT_SIZE, alignment=ft.Alignment.CENTER,
                             content=item_icon(entry["item"], ICON_SIZE))]
    if entry["amount"] > 1:
        controls.append(ft.Container(right=5, bottom=3,
                                     content=ft.Text(str(entry["amount"]), size=12, color=t.NORMAL_TEXT,
                                                     weight=ft.FontWeight.BOLD)))
    return ft.Container(width=SLOT_SIZE, height=SLOT_SIZE, opacity=opacity, content=ft.Stack(controls=controls))


def slot_box(content: ft.Control | None = None, selected: bool = False):
    return ft.Container(width=SLOT_SIZE, height=SLOT_SIZE,
                        bgcolor=t.PANEL_INNER_BG,
                        border=ft.Border.all(2, t.MAP_SELECTED) if selected else ft.Border.all(1, t.MAP_SECTION_BORDER),
                        border_radius=6,
                        content=content)


def item_tooltip(entry: dict) -> str:
    return entry["item"]["name"] + (f" x{entry['amount']}" if entry["amount"] > 1 else "")


def item_slot(slot: str, entry: dict | None, actions: dict):
    """A slot that accepts drops. When it holds an item, the item can be dragged to another slot, a click selects it
    and a right click opens its details. actions = {"drop", "select", "details", "selected_id"}"""
    on_drop = actions["drop"]
    if entry is None:
        inner = slot_box()
    else:
        selected = entry["id"] == actions["selected_id"]
        inner = ft.GestureDetector(
            mouse_cursor=ft.MouseCursor.CLICK,
            on_tap=lambda e: actions["select"](entry["id"]),
            on_secondary_tap=lambda e: actions["details"](entry),
            content=ft.Draggable(group=DRAG_GROUP,
                                 data=slot,
                                 content=slot_box(item_tile(entry), selected),
                                 content_when_dragging=slot_box(item_tile(entry, opacity=0.3)),
                                 content_feedback=item_tile(entry, opacity=0.85),
                                 tooltip=item_tooltip(entry)))

    def accept(e: ft.DragTargetEvent):
        from_slot = e.src.data if e.src is not None else None
        if from_slot:
            on_drop(from_slot, slot)

    return ft.DragTarget(group=DRAG_GROUP, data=slot, on_accept=accept, content=inner)


def equip_slot(slot: str, label: str, by_slot: dict, actions: dict):
    # fixed width: labels of different lengths would otherwise shift the slots of a column out of line
    return ft.Column(spacing=4, width=EQUIP_COLUMN_WIDTH, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                     controls=[item_slot(slot, by_slot.get(slot), actions),
                               ft.Text(label, size=12, color=t.MUTED_TEXT, font_family=t.FONT)])


def panel(content: ft.Control, title: str, icon=None, width: int | None = None):
    # the window's 2 px frame is part of its width, so it grows by 4 to keep the content's size
    return ro_window(content, title=title, icon=icon, padding=PANEL_PADDING, width=width + 4 if width else None)


def tab_button(label: str, selected: bool, on_click):
    return ft.Container(
        expand=True, padding=ft.Padding.symmetric(vertical=6), border_radius=6, alignment=ft.Alignment.CENTER,
        bgcolor=t.INNER_CARD_BG if selected else None, gradient=None if selected else bevel_decoration(),
        border=ft.Border.all(2 if selected else 1, t.WINDOW_BORDER if selected else t.BEVEL_BORDER), on_click=on_click,
        content=ft.Text(label, size=13, font_family=t.FONT, color=t.WINDOW_BORDER if selected else t.NORMAL_TEXT,
                        weight=ft.FontWeight.BOLD if selected else None))


def bag_panel(by_slot: dict, actions: dict, zeny, on_details, on_destroy, tab: int, on_tab):
    """One tab of the bag: BAG_ROWS x BAG_COLUMNS slots, numbered left to right, top to bottom (the tab's first slot
    is the top left; tab N starts at bag_{N * TAB_SIZE}), under the row of tab buttons.
    Under it: the Details and Destroy buttons (icons only, bottom left; act on the selected item) and the zeny (bottom right)"""
    width = BAG_WIDTH - 2 * PANEL_PADDING
    rows = [ft.Container(width=width, content=ft.Row(spacing=SLOT_GAP, controls=[
        tab_button(label, index == tab, lambda e, index=index: on_tab(index)) for index, (label, _) in enumerate(TABS)]))]
    for row in range(BAG_ROWS):
        slots = [bag_slot(tab * TAB_SIZE + row * BAG_COLUMNS + column) for column in range(BAG_COLUMNS)]
        rows.append(ft.Row(spacing=SLOT_GAP, tight=True,
                           controls=[item_slot(slot, by_slot.get(slot), actions) for slot in slots]))
    # fixed width (the grid's): the bag sits in a Row, so it has no width of its own to align against
    # always enabled with a handler: it does nothing until an item is selected
    details_button = ft.IconButton(icon=ft.Icons.MENU_BOOK, icon_color=t.TITLE_TEXT, icon_size=22,
                                   tooltip="Details", on_click=on_details)
    destroy_button = ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color=t.TITLE_TEXT, icon_size=22,
                                   tooltip="Destroy", on_click=on_destroy)
    rows.append(ft.Container(width=width, padding=ft.Padding.only(top=6),
                             content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[ft.Row(spacing=0, tight=True,
                                                             controls=[details_button, destroy_button]),
                                                      zeny_amount(zeny)])))
    return panel(ft.Column(spacing=SLOT_GAP, tight=True, controls=rows), "Inventory", ft.Icons.BACKPACK)


def equipment_panel(character: dict, by_slot: dict, actions: dict):
    def side(slots):
        return ft.Column(spacing=14, controls=[equip_slot(slot, label, by_slot, actions) for slot, label in slots])

    return panel(title="Equipment", icon=ft.Icons.SHIELD, width=EQUIPMENT_WIDTH,
                 content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16, controls=[
                     ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=EQUIP_SPRITE_GAP,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[side(EQUIP_LEFT),
                                      ft.Container(width=SPRITE_BOX_WIDTH, alignment=ft.Alignment.CENTER,
                                                   content=job_sprite(character["job"], height=SPRITE_HEIGHT)),
                                      side(EQUIP_RIGHT)]),
                 ]))


@ft.component
def inventory_page():
    character = get_current_character()
    collapsed, set_collapsed = ft.use_state(True)
    entries, set_entries = ft.use_state(cast("list[dict]", []))
    error, set_error = ft.use_state(cast("str | None", None))
    selected_id, set_selected_id = ft.use_state(cast("int | None", None))   # entry id: it follows the item when moved
    tab, set_tab = ft.use_state(0)   # the open bag tab (index in TABS)

    async def load():
        if character is None:
            return
        try:
            set_entries(await InventoryService.get_inventory(character["id"]))
            set_error(None)
        except ApiError as api_error:
            set_error(f"Could not load the inventory ({api_error.status_code})")

    def on_mount():
        ft.context.page.run_task(load)
        return None

    ft.use_effect(on_mount, [])

    if character is None:
        return ft.Container(expand=True, alignment=ft.Alignment.CENTER, bgcolor=t.BACKGROUND_OPACITY,
                            content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                                ft.Text("No character selected", color=t.NORMAL_TEXT, font_family=t.FONT),
                                ft.Button(content=ft.Text("Back to Character Selection", font_family=t.FONT),
                                          on_click=lambda e: ft.context.page.navigate("/char_selection"))]))

    def drop(from_slot: str, to_slot: str):
        """Moves locally at once (so the drop feels instant), then saves; the backend's answer is the truth"""
        moved = move_entries(entries, from_slot, to_slot)
        if moved is None:   # not equippable there: the item stays where it was
            return
        set_entries(moved)

        async def save():
            try:
                set_entries(await InventoryService.move_item(character["id"], from_slot, to_slot))
            except ApiError:
                await load()

        ft.context.page.run_task(save)

    def show_details(entry: dict):
        page = ft.context.page
        page.show_dialog(item_details_dialog(entry["item"], entry["amount"], lambda e: page.pop_dialog()))

    def select(entry_id: int):
        set_selected_id(None if entry_id == selected_id else entry_id)

    by_slot = {entry["slot"]: entry for entry in entries}
    selected_entry = next((entry for entry in entries if entry["id"] == selected_id), None)
    actions = {"drop": drop, "select": select, "details": show_details, "selected_id": selected_id}

    def on_details(e):
        if selected_entry is not None:
            show_details(selected_entry)

    def on_destroy(e):
        """Asks first; on confirm the item (the whole pile) is removed at once and then deleted in the backend"""
        if selected_entry is None:
            return
        page = ft.context.page
        entry = selected_entry

        async def destroy():
            try:
                set_entries(await InventoryService.destroy_item(character["id"], entry["id"]))
            except ApiError:
                await load()

        def confirm(e):
            page.pop_dialog()
            set_entries([other for other in entries if other["id"] != entry["id"]])
            set_selected_id(None)
            page.run_task(destroy)

        page.show_dialog(destroy_item_dialog(entry["item"], entry["amount"], confirm, lambda e: page.pop_dialog()))

    header = ft.Text("Inventory", size=28, font_family=t.FONT, color=t.TITLE_TEXT, weight=ft.FontWeight.BOLD)

    body: list[ft.Control] = [header]
    if error:
        body.append(ft.Text(error, color=t.DAMAGE_TEXT, font_family=t.FONT))
    body.append(ft.Row(spacing=PANEL_GAP, vertical_alignment=ft.CrossAxisAlignment.START,
                       controls=[bag_panel(by_slot, actions, character["zeny"], on_details, on_destroy, tab, set_tab),
                                 equipment_panel(character, by_slot, actions)]))

    # same frame as the profile: maximum width, centered; narrower windows shrink it
    main_content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO,
                             horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                             controls=[ft.Container(width=CONTENT_WIDTH,
                                                    content=ft.Column(spacing=16, controls=body))])

    return ft.Container(expand=True, bgcolor=t.BACKGROUND_OPACITY,
                        content=ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.START,
                                       controls=[sidebar(collapsed, lambda e: set_collapsed(not collapsed)),
                                                 ft.Container(expand=True, padding=24, content=main_content)]))
