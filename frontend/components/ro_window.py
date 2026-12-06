import flet as ft
import themes as t


def _gradient(colors):
    return ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER, colors=colors)


def title_bar(title: str, icon=None, subtitle_controls: list | None = None, action: ft.Control | None = None,
              size: int = 16):
    """Glossy blue bar of a Ragnarok window: optional icon, bold white title, optional extra lines and an action."""
    heading = ft.Row(spacing=8, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
        *([ft.Icon(icon, size=size + 4, color=t.WINDOW_TITLE_TEXT)] if icon else []),
        ft.Text(title, size=size, weight=ft.FontWeight.BOLD, color=t.WINDOW_TITLE_TEXT, font_family=t.FONT),
    ])
    return ft.Container(
        gradient=_gradient(t.WINDOW_TITLE_GRADIENT), padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border=ft.Border(bottom=ft.BorderSide(1, t.WINDOW_BORDER)),
        content=ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[ft.Column(spacing=0, tight=True, controls=[heading, *(subtitle_controls or [])]),
                                 *([action] if action else [])]),
    )


def ro_window(content: ft.Control, title: str | None = None, icon=None, subtitle_controls: list | None = None,
              action: ft.Control | None = None, expand: int | bool | None = None, width: int | None = None,
              height: int | None = None, padding=None, title_size: int = 16, bar: ft.Control | None = None, fill_height: bool = False):
    """Window frame used across the game: navy border, title bar (or a custom `bar`) and a pale blue body.
    With `expand`, `height` or `fill_height` (a parent that stretches it) the body fills the window so the content can use the available height."""
    top = bar if bar is not None else (title_bar(title, icon, subtitle_controls, action, title_size) if title else None)
    # a fixed height, or a parent that stretches the window (fill_height), is filled by the body, not left half-empty
    fill = bool(expand) or height is not None or fill_height
    body = ft.Container(expand=fill or None, gradient=_gradient(t.WINDOW_BODY_GRADIENT),
                        padding=padding if padding is not None else ft.Padding(left=14, top=12, right=14, bottom=14),
                        content=content)
    return ft.Container(
        expand=expand, width=width, height=height, border=ft.Border.all(2, t.WINDOW_BORDER), border_radius=6,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        shadow=ft.BoxShadow(blur_radius=6, color=t.BEVEL_SHADOW, offset=ft.Offset(1, 2)),
        content=ft.Column(spacing=0, expand=fill or None, controls=[*([top] if top else []), body]),
    )


def bevel_decoration(hover: bool = False):
    """Background of the bevelled grey-blue buttons (sidebar, small actions)."""
    return _gradient(t.BEVEL_HOVER_GRADIENT if hover else t.BEVEL_GRADIENT)
