#---------------------------------------------------------------------------------------------------
# themes
# set of functions defining the different theme definitions
# Examples include defining the colors used for different states (Over max/min = red, close to max/min = yellow)
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# GUI Related
import dearpygui.dearpygui as dpg
from dearpygui_ext.themes import create_theme_imgui_light
from dearpygui_ext.themes import create_theme_imgui_dark

#-------------------------------------------------------------------------------------
# General Themes
#-------------------------------------------------------------------------------------

def light_theme() -> str | int:
	theme_id = create_theme_imgui_light()
	return theme_id

def dark_theme() -> str | int:
	theme_id = create_theme_imgui_dark()
	return theme_id

#-------------------------------------------------------------------------------------
# Themes When Switching Colors of Objects
#-------------------------------------------------------------------------------------

def child_window_alert_flash_theme() -> str | int:
	with dpg.theme() as cw_theme_default:
		with dpg.theme_component(dpg.mvChildWindow):
			dpg.add_theme_color(dpg.mvThemeCol_Border, (255, 150, 40, 150))
			dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 3)
	return cw_theme_default

def child_window_alert_flash_default_theme() -> str | int:
	with dpg.theme() as cw_theme_default:
		with dpg.theme_component(dpg.mvChildWindow):
			#dpg.add_theme_color(dpg.mvThemeCol_Text, (60, 60, 60))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_Border, (0, 0, 0, 0))
	return cw_theme_default

def child_window_theme() -> str | int:
	with dpg.theme() as cw_theme:
		with dpg.theme_component(dpg.mvChildWindow, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (60, 60, 60))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_Border, (255, 255, 255))
	return cw_theme

def button_transparant_theme() -> str | int:
	with dpg.theme() as bg_theme:
		with dpg.theme_component(dpg.mvButton):
			# set text alignment on button to align to the center
			dpg.add_theme_style(dpg.mvStyleVar_ButtonTextAlign, 0.5, 0.5, category=dpg.mvThemeCat_Core)
			# set the colour of all states of the button to be transparant
			dpg.add_theme_color(dpg.mvThemeCol_Button, (0, 0, 0, 0), category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 0, 0, 0), category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (0, 0, 0, 0), category=dpg.mvThemeCat_Core)
	return bg_theme

def button_readout_theme() -> str | int:
	with dpg.theme() as readout_theme:
		with dpg.theme_component(dpg.mvButton, enabled_state=False):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (51, 51, 55))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (51, 51, 55))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (51, 51, 55))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)

	return readout_theme

def button_readout_theme_white() -> str | int:
	with dpg.theme() as readout_theme_white:
		with dpg.theme_component(dpg.mvButton, enabled_state=False):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (250, 250, 250))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)
	
	return readout_theme_white

def button_readout_theme_green() -> str | int:
	with dpg.theme() as readout_theme_green:
		with dpg.theme_component(dpg.mvButton, enabled_state=False):
			#dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (20, 210, 0, 100))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (20, 210, 0, 100))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (20, 210, 0, 100))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)
			#dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			#dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)

	return readout_theme_green

def button_readout_theme_yellow() -> str | int:
	with dpg.theme() as readout_theme_yellow:
		with dpg.theme_component(dpg.mvButton, enabled_state=False):
			#dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (200, 210, 0, 100))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (200, 210, 0, 100))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (200, 210, 0, 100))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)

	return readout_theme_yellow

def button_readout_theme_red() -> str | int:
	with dpg.theme() as readout_theme_red:
		with dpg.theme_component(dpg.mvButton, enabled_state=False):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (100, 20, 0, 150))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (100, 20, 0, 150))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (100, 20, 0, 150))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)

	return readout_theme_red

def button_enabled_theme() -> str | int:
	with dpg.theme() as enabled_theme:
		with dpg.theme_component(dpg.mvButton, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (51, 51, 55))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (29, 151, 236, 103))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 119, 200, 153))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1, category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_Border, (100, 100, 100))
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0, -0, category=dpg.mvThemeCat_Core)

	return enabled_theme

def button_enabled_theme_white() -> str | int:
	with dpg.theme() as enabled_theme_white:
		with dpg.theme_component(dpg.mvButton, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (29, 151, 236, 103))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 119, 200, 153))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)

	return enabled_theme_white

def button_enabled_theme_green() -> str | int:
	with dpg.theme() as enabled_theme_green:
		with dpg.theme_component(dpg.mvButton, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (20, 210, 0, 150))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (29, 151, 236, 103))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 119, 200, 153))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)

	return enabled_theme_green

def button_enabled_theme_yellow() -> str | int:
	with dpg.theme() as enabled_theme_yellow:
		with dpg.theme_component(dpg.mvButton, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (200, 210, 0))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (29, 151, 236, 103))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 119, 200, 153))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)

	return enabled_theme_yellow

def button_enabled_theme_red() -> str | int:
	with dpg.theme() as enabled_theme_red:
		with dpg.theme_component(dpg.mvButton, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (20, 20, 20))
			dpg.add_theme_color(dpg.mvThemeCol_Button, (210, 20, 0, 150))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (29, 151, 236, 103))
			dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 119, 200, 153))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
			dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 3, -3, category=dpg.mvThemeCat_Core)

	return enabled_theme_red

def drag_theme_default() -> str | int:
	with dpg.theme() as drag_theme:
		drag_components = [dpg.mvDragFloat, dpg.mvDragInt, dpg.mvDragDouble]
		for drag_type in drag_components:
			with dpg.theme_component(drag_type, enabled_state=True):
				dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
				dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (51, 51, 55))
				dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1, category=dpg.mvThemeCat_Core)
				dpg.add_theme_color(dpg.mvThemeCol_Border, (100, 100, 100))
				#dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2, -2, category=dpg.mvThemeCat_Core)

	return drag_theme

def drag_theme_red() -> str | int:
	with dpg.theme() as drag_theme:
		drag_components = [dpg.mvDragFloat, dpg.mvDragInt, dpg.mvDragDouble]
		for drag_type in drag_components:
			with dpg.theme_component(drag_type, enabled_state=True):
				dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
				dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (210, 20, 0, 150))
				#dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1, category=dpg.mvThemeCat_Core)
				#dpg.add_theme_color(dpg.mvThemeCol_Border, (51, 51, 55))
				#dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2, -2, category=dpg.mvThemeCat_Core)

	return drag_theme

def drag_theme_yellow() -> str | int:
	with dpg.theme() as drag_theme:
		drag_components = [dpg.mvDragFloat, dpg.mvDragInt, dpg.mvDragDouble]
		for drag_type in drag_components:
			with dpg.theme_component(drag_type, enabled_state=True):
				dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
				dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (255, 150, 40, 150))
				#dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1, category=dpg.mvThemeCat_Core)
				#dpg.add_theme_color(dpg.mvThemeCol_Border, (51, 51, 55))
				#dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2, -2, category=dpg.mvThemeCat_Core)

	return drag_theme

def border_theme() -> str | int:
	with dpg.theme() as border_theme:
		with dpg.theme_component(dpg.mvAll):
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 2, category=dpg.mvThemeCat_Core)
	return border_theme

def set_background_white_theme() -> str | int:
	with dpg.theme() as theme_set_bg_white:
		with dpg.theme_component(dpg.mvAll):
			dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (240, 240, 240, 200), category=dpg.mvThemeCat_Core)

	return theme_set_bg_white

def text_theme_default() -> str | int:
	with dpg.theme() as text_theme:
		with dpg.theme_component(dpg.mvAll, enabled_state=True):
			dpg.add_theme_color(dpg.mvThemeCol_Text, (250, 250, 250))
			dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (51, 51, 55))
			dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1, category=dpg.mvThemeCat_Core)
			dpg.add_theme_color(dpg.mvThemeCol_Border, (100, 100, 100))
			#dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2, -2, category=dpg.mvThemeCat_Core)

	return text_theme

def set_allign_center_theme() -> str | int:
	with dpg.theme() as align_text_centre:
		with dpg.theme_component(dpg.mvAll):
			dpg.add_theme_style(dpg.mvStyleVar_ButtonTextAlign, 0.5, category=dpg.mvThemeCat_Core)

	return align_text_centre

def plot_theme() -> str | int:
	with dpg.theme() as plot_theme:
		with dpg.theme_component(dpg.mvPlot):
			dpg.add_theme_color(dpg.mvPlotCol_AxisGrid, (0, 0, 0, 255), category=dpg.mvThemeCat_Plots)
			dpg.add_theme_style(dpg.mvPlotStyleVar_LineWeight, 3, category=dpg.mvThemeCat_Plots)

	return plot_theme