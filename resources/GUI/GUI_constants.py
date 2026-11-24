#---------------------------------------------------------------------------------------------------
#   GUI constants contain all the GUI resources, such as themes, fonts, and other constants
#   This must be seperate from constants.py, because it requires the GUI to be initialized 
#   (dpg.create_context()) to have been called before it is imported
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from resources.GUI import themes
from resources.GUI import fonts

#---------------------------------------------------------------------------------------------------
#   Themes
#---------------------------------------------------------------------------------------------------

THEME_LIGHT = themes.create_theme_imgui_light()
THEME_DARK = themes.create_theme_imgui_dark()

THEME_CHILD_WINDOW = themes.child_window_theme()
THEME_BTN_TRANSPARENT = themes.button_transparant_theme()    
THEME_BTN_READOUT = themes.button_readout_theme()
THEME_BTN_READOUT_WHITE = themes.button_readout_theme_white()
THEME_BTN_READOUT_YELLOW = themes.button_readout_theme_yellow()
THEME_BTN_READOUT_GREEN = themes.button_readout_theme_green()
THEME_BTN_READOUT_RED = themes.button_readout_theme_red()
THEME_BTN_ENABLED = themes.button_enabled_theme()
THEME_BTN_ENABLED_WHITE = themes.button_enabled_theme_white()
THEME_BTN_ENABLED_YELLOW = themes.button_enabled_theme_yellow()
THEME_BTN_ENABLED_GREEN = themes.button_enabled_theme_green()
THEME_BTN_ENABLED_RED = themes.button_enabled_theme_red()   

THEME_BORDER = themes.border_theme()
THEME_BACKGROUND_WHITE = themes.set_background_white_theme()
THEME_ALLIGN_CENTER = themes.set_allign_center_theme()
THEME_PLOT = themes.plot_theme()

THEME_DRAG = themes.drag_theme_default()
THEME_DRAG_RED = themes.drag_theme_red() 
THEME_DRAG_YELLOW = themes.drag_theme_yellow()

THEME_TEXT = themes.text_theme_default()

THEME_ALERT_FLASH_DEFAULT = themes.child_window_alert_flash_default_theme()
THEME_ALERT_FLASH = themes.child_window_alert_flash_theme()
#---------------------------------------------------------------------------------------------------
#	FONTS
#---------------------------------------------------------------------------------------------------

(FONT_DEFAULT, FONT_SMALL, FONT_MEDIUM, FONT_BIG, FONT_BOLD) = fonts.add_fonts()    

#---------------------------------------------------------------------------------------------------
#	LIMITS
#---------------------------------------------------------------------------------------------------
LIMIT_RED_MAX = 1
LIMIT_YELLOW_MAX = 0.85
LIMIT_YELLOW_MIN = 0.15
LIMIT_RED_MIN = 0 

#---------------------------------------------------------------------------------------------------
#	GUI CONSTANTS
#---------------------------------------------------------------------------------------------------
COLOR_RED = (239, 71, 111, 255)
COLOR_GREEN = (6, 214, 160, 255) 
COLOR_YELLOW = (255, 209, 109, 255)
COLOR_WHITE = (255, 255, 255, 255)
COLOR_BLUE = (0, 174, 239, 255)
COLOR_LIST_HEADER = (200, 200, 200, 255)
COLOR_DRAW_LINE = (50, 50 ,50 ,255)
COLOR_DRAW_D = (240, 240, 240, 255)

SIZE_BORDER =  8 # dpg.mvStyleVar_WindowPadding
SIZE_MENU_BAR = 26
SIZE_TAB = 28

FONT_WIDTH_SMALL = 5
FONT_WIDTH_MEDIUM = 9.5

PAYLOAD_PLOT_DRAG = "ADD_TO_PLOT"