import flet as ft
import themes as t
from components.zeny_badge import format_zeny
from services.api_client import ApiError
from services.inventory_service import InventoryService
from services.session_state import set_current_character

DRAG_GROUP = "trade"
TILE = 60
ICON = 36


def icon_of(item: dict, size: int):
    if item.get("icon"):
        return ft.Image(src=item["icon"], width=size, height=size, fit=ft.BoxFit.CONTAIN,
                        filter_quality=ft.FilterQuality.NONE)
    return ft.Icon(ft.Icons.INVENTORY_2, size=size, color=t.TITLE_TEXT)


def text(value: str, size: float = 13, color: str = t.NORMAL_TEXT, **kwargs) -> ft.Text:
    return ft.Text(value, size=size, color=color, font_family=t.FONT, **kwargs)


class TradeDialog:
    """Pop up where the player sells bag items to a vendor. The bag's items are on the left; dragging one to the
    right adds it to the sale (asking how many when there is a pile) and the total is shown at once. Nothing is
    sold until OK. The dialog is not part of a page's component tree, so it redraws itself with update()."""

    def __init__(self, page: ft.Page, character: dict, vendor: dict, entries: list[dict], on_sold):
        self.page = page
        self.character = character
        self.vendor = vendor
        self.entries = {entry["id"]: entry for entry in entries}   # bag entries only
        self.order = [entry["id"] for entry in entries]
        self.sale: dict[int, int] = {}    # entry id -> units to sell
        self.asking: int | None = None    # entry id waiting for a quantity
        self.quantity_text = "1"
        self.error = ""
        self.busy = False
        self.on_sold = on_sold
        self.dialog = ft.AlertDialog(modal=True, bgcolor=t.PANEL_BG, content=self.build(),
                                     title=text(f"{vendor['name']} - Sell", 18, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
                                     actions=self.actions(), actions_alignment=ft.MainAxisAlignment.END)

    # ---------- numbers ----------
    def left_of(self, entry_id: int) -> int:
        return self.entries[entry_id]["amount"] - self.sale.get(entry_id, 0)

    def total(self) -> int:
        return sum(self.entries[i]["item"].get("sell_price", 0) * amount for i, amount in self.sale.items())

    # ---------- actions ----------
    def redraw(self):
        self.dialog.content = self.build()
        self.dialog.actions = self.actions()
        self.dialog.update()

    def add_to_sale(self, entry_id: int, amount: int):
        self.sale[entry_id] = self.sale.get(entry_id, 0) + amount
        self.error = ""
        self.redraw()

    def on_drop(self, event: ft.DragTargetEvent):
        entry_id = event.src.data if event.src is not None else None
        if entry_id not in self.entries or self.left_of(entry_id) <= 0:
            return
        if self.left_of(entry_id) == 1:
            self.add_to_sale(entry_id, 1)
        else:   # a pile: ask how many
            self.asking = entry_id
            self.quantity_text = "1"
            self.error = ""
            self.redraw()

    def remove_from_sale(self, entry_id: int):
        self.sale.pop(entry_id, None)
        self.redraw()

    def confirm_quantity(self, e):
        entry_id = self.asking
        try:
            amount = int(self.quantity_text)
        except ValueError:
            amount = 0
        maximum = self.left_of(entry_id)
        if not 1 <= amount <= maximum:
            self.error = f"Type a number from 1 to {maximum}"
            self.redraw()
            return
        self.asking = None
        self.add_to_sale(entry_id, amount)

    def cancel_quantity(self, e):
        self.asking = None
        self.error = ""
        self.redraw()

    def close(self, e=None):
        self.page.pop_dialog()

    async def confirm_sale(self, e=None):
        if not self.sale or self.busy:
            return
        self.busy = True
        try:
            result = await InventoryService.sell_items(
                self.character["id"], [{"entry_id": i, "amount": a} for i, a in self.sale.items()])
        except ApiError as error:
            self.busy = False
            self.error = str(error.detail)
            self.redraw()
            return
        set_current_character(result["character"])
        self.page.pop_dialog()
        self.on_sold(result)

    # ---------- layout ----------
    def bag_tile(self, entry_id: int) -> ft.Control:
        entry = self.entries[entry_id]
        left = self.left_of(entry_id)
        item = entry["item"]
        tile = ft.Container(width=TILE, height=TILE, border=ft.Border.all(1, t.CARD_BORDER), border_radius=4,
                            bgcolor=t.INNER_CARD_BG, content=ft.Stack(controls=[
                                ft.Container(width=TILE, height=TILE, alignment=ft.Alignment.CENTER,
                                             content=icon_of(item, ICON)),
                                *([ft.Container(right=4, bottom=2, content=text(str(left), 12, t.NORMAL_TEXT,
                                                                                weight=ft.FontWeight.BOLD))]
                                  if left > 1 else []),
                            ]))
        return ft.Draggable(group=DRAG_GROUP, data=entry_id, content=tile, content_feedback=tile,
                            content_when_dragging=ft.Container(width=TILE, height=TILE, opacity=0.3, content=tile),
                            tooltip=f"{item['name']} - {format_zeny(item.get('sell_price'))} each")

    def sale_line(self, entry_id: int) -> ft.Control:
        item = self.entries[entry_id]["item"]
        amount = self.sale[entry_id]
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=4), border_radius=4, bgcolor=t.INNER_CARD_BG,
            border=ft.Border.all(1, t.CARD_BORDER),
            content=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                icon_of(item, 28),
                ft.Column(expand=True, spacing=0, controls=[
                    text(f"{item['name']} x{amount}", 13, weight=ft.FontWeight.BOLD, no_wrap=True,
                         overflow=ft.TextOverflow.ELLIPSIS),
                    text(f"{format_zeny(item.get('sell_price'))} each", 11, t.MUTED_TEXT)]),
                text(format_zeny(item.get("sell_price", 0) * amount), 13, t.MAP_LEVEL_TEXT, weight=ft.FontWeight.BOLD),
                ft.IconButton(icon=ft.Icons.CLOSE, icon_size=16, icon_color=t.MUTED_TEXT, tooltip="Remove",
                              on_click=lambda e, i=entry_id: self.remove_from_sale(i)),
            ]))

    def quantity_popup(self) -> ft.Control:
        entry = self.entries[self.asking]
        item = entry["item"]
        maximum = self.left_of(self.asking)

        def changed(e):
            self.quantity_text = e.control.value

        field = ft.TextField(value=self.quantity_text, width=110, text_align=ft.TextAlign.CENTER, autofocus=True,
                             keyboard_type=ft.KeyboardType.NUMBER, on_change=changed, on_submit=self.confirm_quantity,
                             input_filter=ft.NumbersOnlyInputFilter(), color=t.NORMAL_TEXT)

        def use_max(e):
            self.quantity_text = str(maximum)
            self.redraw()

        card = ft.Container(
            width=300, padding=16, border_radius=6, bgcolor=t.PANEL_BG, border=ft.Border.all(2, t.WINDOW_BORDER),
            content=ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
                    icon_of(item, 32), text(item["name"], 16, t.TITLE_TEXT, weight=ft.FontWeight.BOLD)]),
                text(f"How many? (you have {maximum})", 13),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
                    field, ft.Button(content=text("MAX", 12, t.BUTTON_TEXT), bgcolor=t.BUTTON_SECONDARY,
                                     on_click=use_max)]),
                *([text(self.error, 12, t.DEFEAT_TEXT)] if self.error else []),
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
                    ft.Button(content=text("CANCEL", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_SECONDARY,
                              on_click=self.cancel_quantity),
                    ft.Button(content=text("OK", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_PRIMARY,
                              on_click=self.confirm_quantity)]),
            ]))
        return ft.Container(expand=True, bgcolor=ft.Colors.with_opacity(0.45, "#1B2A47"),
                            alignment=ft.Alignment.CENTER, content=card)

    def build(self) -> ft.Control:
        bag = [self.bag_tile(i) for i in self.order if self.left_of(i) > 0]
        left = ft.Container(
            expand=True, padding=10, border_radius=6, border=ft.Border.all(1, t.CARD_BORDER),
            content=ft.Column(expand=True, spacing=8, controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    text("Your items", 15, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
                    text(f"Zeny: {format_zeny(self.character['zeny'])}", 13, t.MAP_LEVEL_TEXT)]),
                ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[
                    ft.Row(wrap=True, spacing=6, run_spacing=6, controls=bag) if bag
                    else text("Nothing left to sell", 12, t.MUTED_TEXT)]),
            ]))

        lines = [self.sale_line(i) for i in self.sale]
        drop_area = ft.DragTarget(
            group=DRAG_GROUP, on_accept=self.on_drop, content=ft.Container(
                expand=True, padding=8, border_radius=6, bgcolor=t.PANEL_INNER_BG,
                border=ft.Border.all(1, t.CARD_BORDER),
                content=ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=6, controls=lines) if lines
                else ft.Container(expand=True, alignment=ft.Alignment.CENTER,
                                  content=text("Drag items here to sell them", 13, t.MUTED_TEXT))))
        right = ft.Container(
            expand=True, padding=10, border_radius=6, border=ft.Border.all(1, t.CARD_BORDER),
            content=ft.Column(expand=True, spacing=8, controls=[
                text(f"{self.vendor['name']} receives", 15, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
                ft.Container(expand=True, content=drop_area),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                    text("Total", 15, t.TITLE_TEXT, weight=ft.FontWeight.BOLD),
                    text(format_zeny(self.total()), 18, t.MAP_LEVEL_TEXT, weight=ft.FontWeight.BOLD)]),
                *([text(self.error, 12, t.DEFEAT_TEXT)] if self.error and self.asking is None else []),
            ]))
        body = ft.Row(spacing=12, controls=[left, right])
        base = ft.Container(width=720, height=380, content=body)
        if self.asking is None:
            return base
        return ft.Container(width=720, height=380, content=ft.Stack(controls=[base, self.quantity_popup()]))

    def actions(self) -> list[ft.Control]:
        return [
            ft.Button(content=text("CANCEL", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_SECONDARY, on_click=self.close),
            ft.Button(content=text("OK", 13, t.BUTTON_TEXT), bgcolor=t.BUTTON_PRIMARY,
                      disabled=not self.sale or self.asking is not None, on_click=self.confirm_sale),
        ]


async def open_sell_dialog(page: ft.Page, character: dict, vendor: dict, on_sold):
    """Loads the bag and opens the trade pop up with the vendor (equipped items are not offered)."""
    try:
        inventory = await InventoryService.get_inventory(character["id"])
    except ApiError as error:
        print(f"Failed to load the inventory: {error.detail}")
        return
    bag = [entry for entry in inventory if entry["slot"].startswith("bag_")]
    page.show_dialog(TradeDialog(page, character, vendor, bag, on_sold).dialog)
