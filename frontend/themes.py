import flet as ft


# Light theme shared with the management panel (management/src/styles.css): pale blue-gray page, white windows,
# thin blue-gray borders, blue accent, Segoe UI (the panel's Inter falls back to the system font too).
FONT = "Segoe UI"

# BACKGROUND
BACKGROUND_OPACITY = "#E6EBF2"   # page background (solid base under the faded pictures)
CARD_BG = "#FFFFFF"
PANEL_BG = "#FFFFFF"


# BUTTONS (white text: BUTTON_TEXT)
BUTTON_PRIMARY = "#3F74C7"
BUTTON_SECONDARY = "#6B7A99"
BUTTON_ALERT = "#C0453C"
BUTTON_TEXT = "#FFFFFF"
BUTTON_TURN_END = "#B8892A"   # "Turn End": the panel's gold
BUTTON_TURN_END_TEXT = "#FFFFFF"


# TEXT
NORMAL_TEXT = "#27314A"
TITLE_TEXT = "#27314A"
MUTED_TEXT = "#8A94A8"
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
CARD_BORDER_SELECTED = "#3F74C7"
BUTTON_CREATE_BORDER = "#9DBBE8"
BUTTON_DELETE_BORDER = "#C0453C"
CARD_BORDER = "#CFD8E4"
HOVER_BG = "#E5EEFB"   # hovered sidebar items (the panel's accent-soft)


# STATUS BARS
STAT_BAR_BG = "#E3E8EF"
HP_BAR_COLOR = "#C0453C"
EXP_BAR_COLOR = "#3F74C7"


# MAP SCREEN
MAP_PANEL_BORDER = "#B7C4D6"        # frame of the map title card
MAP_TITLE_TEXT = "#3F74C7"
MAP_LIGHT_TEXT = "#5C6780"
MAP_SECTION_BG = ft.Colors.with_opacity(0.92, "#FFFFFF")   # "In the area" / "Routes" / "Monsters nearby"
MAP_SECTION_BORDER = "#CFD8E4"       # outline of sections and their cards
MAP_DIVIDER = "#E3E8EF"              # line under the header and under each section title
MAP_MUTED_TEXT = "#8A94A8"           # greetings, route direction, "Building"
MAP_MARKER_BG = ft.Colors.with_opacity(0.88, "#FFFFFF")    # place labels drawn over the map image
MAP_MARKER_BORDER = "#B7C4D6"        # place chips / markers when not selected
MAP_SELECTED = "#3F74C7"             # selected place chip, marker and route card
MAP_LEVEL_TEXT = "#B8892A"           # "Lv 1-10" on route cards
MAP_ZONE_SAFE = "#2F8A57"            # "Safe Zone"


# BATTLE BOARD
GRID_LINE_COLOR = "#C4C4C4"
# Single tile color: the battlefield's ground tone (~#837654), kept translucent and subtle
TILE_COLOR = ft.Colors.with_opacity(0.15, "#837654")
PANEL_INNER_BG = "#F6F8FB"     # inset boxes inside the combat panels (log, round/time)
PAGE_BACKGROUND_COLOR = "#E6EBF2"
PLACEHOLDER_BACKGROUND_COLOR = "#EEF2F8"
BOARD_BORDER_COLOR = "#B7C4D6"
VALID_TILE_COLOR = ft.Colors.with_opacity(0.40, "#3F74C7")
INVALID_TILE_COLOR = ft.Colors.with_opacity(0.40, "#C0453C")
ATTACK_TILE_COLOR = ft.Colors.with_opacity(0.35, "#E5484D")   # selected skill's range
