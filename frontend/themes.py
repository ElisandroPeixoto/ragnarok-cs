import flet as ft


# Ragnarok Online window look: navy-framed windows with a glossy blue title bar and a pale blue body, bevelled
# grey-blue buttons, dark navy text, Segoe UI. ro_window (components/ro_window.py) builds the windows from these.
FONT = "Segoe UI"

# BACKGROUND
BACKGROUND_OPACITY = "#DCE6F4"   # page background (solid base under the faded pictures)
CARD_BG = "#F3F7FC"
PANEL_BG = "#E3ECF8"


# BUTTONS (white text: BUTTON_TEXT)
BUTTON_PRIMARY = "#2F63B0"
BUTTON_SECONDARY = "#5F7090"
BUTTON_ALERT = "#B83A3A"
BUTTON_TEXT = "#FFFFFF"
BUTTON_TURN_END = "#C8942A"   # "Turn End": the panel's gold
BUTTON_TURN_END_TEXT = "#FFFFFF"


# TEXT
NORMAL_TEXT = "#1B2A47"
TITLE_TEXT = "#1B2A47"
MUTED_TEXT = "#5F6F8C"
AP_TEXT = "#B8892A"                    # Action Points, highlighted on the unit and skill cards
AP_BG = ft.Colors.with_opacity(0.14, "#B8892A")
AP_TEXT_SUBTLE = "#9A7A34"             # AP on the unit cards: a muted gold, discreet next to the HP
AP_BG_SUBTLE = ft.Colors.with_opacity(0.07, "#B8892A")
DAMAGE_TEXT = "#C0453C"                 # damage in the battle log
VICTORY_TEXT = "#B8892A"                # "Victory!" on the result pop up
DEFEAT_TEXT = "#C0453C"                 # "Defeat" on the result pop up
LEVEL_UP_TEXT = "#B8892A"               # "Level N" in the battle log
DAMAGE_POPUP_BY_PLAYER = "#FFFFFF"      # floating number when the hero hits a monster (drawn over the board image)
DAMAGE_POPUP_BY_ENEMY = "#FF1A1A"       # floating number when a monster hits the hero
DAMAGE_POPUP_OUTLINE = "#000000"        # shadow that keeps the number readable over the board


# BORDERS
CARD_BORDER_SELECTED = "#2F63B0"
BUTTON_CREATE_BORDER = "#9DBBE8"
BUTTON_DELETE_BORDER = "#C0453C"
CARD_BORDER = "#8FA6C4"
HOVER_BG = "#CFE0F7"   # hovered sidebar items (the panel's accent-soft)


# STATUS BARS
STAT_BAR_BG = "#B9C8DC"
HP_BAR_COLOR = "#C0453C"
EXP_BAR_COLOR = "#3F74C7"


# MAP SCREEN
MAP_PANEL_BORDER = "#1F3F73"        # frame of the map title card
MAP_TITLE_TEXT = "#FFFFFF"
MAP_LIGHT_TEXT = "#3E4F6E"
MAP_SECTION_BG = ft.Colors.with_opacity(0.95, "#DCE8F7")   # "In the area" / "Routes" / "Monsters nearby"
MAP_SECTION_BORDER = "#8FA6C4"       # outline of sections and their cards
MAP_DIVIDER = "#9DB3D1"              # line under the header and under each section title
MAP_MUTED_TEXT = "#5F6F8C"           # greetings, route direction, "Building"
MAP_MARKER_BG = ft.Colors.with_opacity(0.92, "#F3F7FC")    # place labels drawn over the map image
MAP_MARKER_BORDER = "#6E86A8"        # place chips / markers when not selected
MAP_SELECTED = "#2F63B0"             # selected place chip, marker and route card
MAP_LEVEL_TEXT = "#9A6F12"           # "Lv 1-10" on route cards
MAP_ZONE_SAFE = "#2F8A57"            # "Safe Zone"


# BATTLE BOARD
GRID_LINE_COLOR = "#C4C4C4"
# Single tile color: the battlefield's ground tone (~#837654), kept translucent and subtle
TILE_COLOR = ft.Colors.with_opacity(0.15, "#837654")
PANEL_INNER_BG = "#EEF3FA"     # inset boxes inside the combat panels (log, round/time)
PAGE_BACKGROUND_COLOR = "#DCE6F4"
PLACEHOLDER_BACKGROUND_COLOR = "#E8EFF9"
BOARD_BORDER_COLOR = "#1F3F73"
VALID_TILE_COLOR = ft.Colors.with_opacity(0.40, "#3F74C7")
INVALID_TILE_COLOR = ft.Colors.with_opacity(0.40, "#C0453C")
ATTACK_TILE_COLOR = ft.Colors.with_opacity(0.35, "#E5484D")   # selected skill's range


# RAGNAROK WINDOWS (components/ro_window.py)
WINDOW_BORDER = "#1F3F73"                 # navy frame around windows, title bars and bevelled buttons
WINDOW_TITLE_TEXT = "#FFFFFF"
WINDOW_TITLE_GRADIENT = ["#4A86CF", "#2B63AE", "#1D4C92"]   # title bar, top to bottom
WINDOW_BODY_GRADIENT = ["#E6EEF9", "#CFDDF1"]               # window body, top to bottom
BEVEL_GRADIENT = ["#E4EAF3", "#B4C2D6"]                     # sidebar / bevelled buttons, top to bottom
BEVEL_HOVER_GRADIENT = ["#F2F7FE", "#C5D8F2"]
BEVEL_BORDER = "#4F6485"
BEVEL_SHADOW = ft.Colors.with_opacity(0.35, "#1F3F73")
INNER_CARD_BG = "#F4F8FD"                 # cards inside a window (NPCs, routes, monsters)
WINDOW_SUBTITLE_TEXT = "#DCE8F8"          # smaller line under a window's title (recommended level, parent map)
