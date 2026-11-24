#---------------------------------------------------------------------------------------------------
# fonts
# Different fonts and font sizes to be used in the GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# GUI Related
import dearpygui.dearpygui as dpg

#-------------------------------------------------------------------------------------
# Fonts
#-------------------------------------------------------------------------------------
def add_fonts() -> tuple [str | int, str | int, str | int, str | int, str | int]:
	with dpg.font_registry():
		# first argument ids the path to the .ttf or .otf file
		default_font = dpg.add_font("./assets/fonts/OpenSans-Light.ttf", 19)
		small_font = dpg.add_font("./assets/fonts/OpenSans-Light.ttf", 15)
		medium_font = dpg.add_font("./assets/fonts/OpenSans-Light.ttf", 25)
		big_font = dpg.add_font("./assets/fonts/OpenSans-Regular.ttf", 35)
		bold_font = dpg.add_font("./assets/fonts/OpenSans-Bold.ttf", 19)
	
	return (default_font, small_font, medium_font, big_font, bold_font)
