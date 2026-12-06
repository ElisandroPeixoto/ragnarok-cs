import os
import flet as ft
from routes import routes
from config import ASSETS_DIR
import themes as t


def app():
    return ft.Router(routes=routes, manage_views=True)

def main(page: ft.Page):
    page.title = "Ragnarok C.S"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(font_family=t.FONT)   # the management panel's light look (see themes.py)
    page.bgcolor = t.BACKGROUND_OPACITY
    page.render_views(app)
    page.update()


if __name__ == "__main__":
    port = os.getenv("PORT")
    if port:
        # hosted (Render): Flet web served on the port Render gives us
        ft.run(main=main, assets_dir=ASSETS_DIR, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=int(port))
    else:
        ft.run(main=main, assets_dir=ASSETS_DIR)
