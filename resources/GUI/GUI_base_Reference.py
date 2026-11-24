#---------------------------------------------------------------------------------------------------
# GUI_Base 
# Class defining how to build the background GUI for the individual GUI elements to populate into
# Differs from GUI by the fact that GUI just ties everything together
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------


if __name__ == '__main__':
    import sys
    # adding the GUI base path to the path so it can find all the imports
    sys.path.append("c:/Users/tommy/OneDrive/Carleton/Fourth Year - Year 1/MAAE 4907/Project/VSCode/GUI Update/")
    
    import dearpygui.dearpygui as dpg
    dpg.create_context()
    from resources.GUI import GUI_constants

else:
    import dearpygui.dearpygui as dpg
    from resources.GUI import GUI_constants
#---------------------------------------------------------------------------------------------------
#   Main Program
#---------------------------------------------------------------------------------------------------
Empty_array = []

class GUIElement:
    """
    Class that does nothing but is used for typing so that there are not a bunch of ignores

    This class shows what attributes each GUI class needs to have
    """
    def __init__(self) -> None:
        self.name = 'test'
        self._status = True

    @property
    def status(self):
        return self._status
    
    @status.setter
    def status(self, value : bool):
        self._status = value
        dpg.configure_item(self.tag_sys_status_button, label=str(self._status))

    @status.getter
    def status(self):
        return self._status


    def build_GUI(self):
        """
        This is where the GUI element would build its GUI
        
        """
        pass

    def build_GUI_status(self, text_x_pos : int, value_x_pos : int, y_pos : int, button_width : int, button_height : int):
        """
        This is the status window in the left side of the GUI saying the status of everything initialized
        This is a template for what that status should involve
        """
        
        self.tag_sys_status_text = "Sys_Status_Text_" + self.name
        self.tag_sys_status_button = "Sys_Status_Button_" + self.name

        dpg.add_text(self.name + ' State', pos=[text_x_pos, y_pos], tag="Sys_Status_Text_" + self.name)
        dpg.add_button(label=str(self.status), pos=[value_x_pos, y_pos], width=button_width, height=button_height, tag=self.tag_sys_status_button, enabled=False)
        dpg.bind_item_theme(self.tag_sys_status_button, GUI_constants.THEME_BTN_DISABLED)


class GUIBase():
    """
    Class defining how to build the background GUI for the individual GUI elements to populate into
    Differs from GUI by the fact that GUI just ties everything together

    Args:
        window: the window to build the GUI into

    Returns: None

    """
    def __init__(self, window : int | str, GUI_elements : list[GUIElement], window_width : int = 1920, window_height : int = 1080) -> None:
        
        # Storing the parameters passed in
        self.window = window
        self.GUI_elements = GUI_elements

        # Vairiables only in the GUI, used to store values calculated or inferred 
        self.connected_components = []
        self.component_status = []

        self.system_assesment = True # True if good False if bad

        for component in GUI_elements:
            self.connected_components.append(component.name) #Get each connected components name
        
        self.check_system_status()

        self._e_stop = True
        self.tag_e_stop = 'E_stop_Button'
        self.tag_e_stop_text = 'E_stop_text'

        self.window_width = window_width
        self.window_height = window_height

        self.border_size =  8 # dpg.mvStyleVar_WindowPadding
        self.menu_bar_size = 26

    @property
    def e_stop(self):
        """
        The e-stop button property to set the GUI update on callback
        """
        return self._e_stop
    
    @e_stop.setter
    def status(self, value : bool):
        self._e_stop = value
        dpg.configure_item(self.tag_e_stop, label=self.on_off_text_conversion(self._e_stop))

    @e_stop.getter
    def status(self):
        return self._e_stop

    def on_off_text_conversion(self, value):
        """
        Converts True/False to On/Off
        """
        if value:
            return 'On'
        else:
            return 'Off'

    def e_stop_callback(self):
        """
        When the E-Stop is pressed, this callback shuts the system down by loading default settings into select devices
        """
        print('E-Stop callback called :)')

    def check_system_status(self):
        """
        Goes through each GUI Element and checks if it is working properly by checking the status attribute
        """
        for component in self.GUI_elements:
            self.component_status.append(component.status) #Get each connected components status
            self.system_assesment &= component.status 
    
    def update_GUI(self):
        """
        For each element in the GUI that needs to be checked every frame, this function sets the new value
        """

        dpg.configure_item("System_Assesment_Button", label=str(self.system_assesment))


    def create_texture_registry(self):
        """
        Creates the texture registry to load images into dpg textures that can be displayed
        """
        width, height, channels, data = dpg.load_image(r"assets\images\PMR_Logo.png")
        with dpg.texture_registry(show=False):
            dpg.add_static_texture(width=width, height=height, default_value=data, tag="logo_tag")

    def resize_callback(self):
        """
        The callback called when the window is resized

        Makes sure that things are still in the correct positions when a resize is done
        """
        width = dpg.get_viewport_client_width()
        height = dpg.get_viewport_client_height()
        
        # E Stop window resize so it always appears on top
        e_stop_window_height = (self.sw_e_stop_height + 20 + self.sw_y_step)
        dpg.configure_item("e_stop_window", pos=[self.border_size, height - (e_stop_window_height + self.border_size)], height=e_stop_window_height)
        dpg.configure_item("status_window", height=height - (e_stop_window_height + 2*self.border_size + self.menu_bar_size))


    def build_status_window(self):
        """
        Builds the left hand status window of the GUI, this includes the main E-Stop as well as the individual component statuses
        """
        #---------------------------------------------------------------------------------------------------
        #   Left Side of Program Status Window
        #---------------------------------------------------------------------------------------------------
        
        sw_width = 300
        self.sw_width = sw_width
        sw_height = self.window_height

        sw_header_x_pos = 10 # Header Label X position
        sw_text_x_pos = 15 # Text Label
        
        sw_button_height = 25 # Height of value readouts
        sw_button_width = 75 # Width of value readouts
        
        sw_value_x_pos = sw_width - sw_button_width - 2*sw_text_x_pos # Default 200 Value for text readout positions

        sw_y_pos = 0 # Status window Y position to keep track where to place GUI elements
        sw_y_step = 10 + sw_button_height
        self.sw_y_step = sw_y_step # Needed for resize callback so needs to be class-level scope

        #------------------------------- Main Power / E-Stop ------------------------------------
        sw_e_stop_width = 280
        sw_e_stop_height = 100 
        self.sw_e_stop_height = sw_e_stop_height # Needs to be self. here since used in class level resize callback as well

        e_stop_window_height = sw_e_stop_height + 20 + sw_y_step  

        with dpg.child_window(pos=[self.border_size, dpg.get_viewport_client_height() - (e_stop_window_height + self.border_size)], width=sw_width, height=e_stop_window_height, no_scrollbar=True, no_scroll_with_mouse=True, tag="e_stop_window") as e_stop_window:
            e_stop_y_pos = 10
            dpg.add_text('E-STOP', pos=[sw_header_x_pos, e_stop_y_pos], tag=self.tag_e_stop_text)
            dpg.bind_item_font(self.tag_e_stop_text, GUI_constants.FONT_MEDIUM)
            e_stop_y_pos += sw_y_step

            dpg.add_button(label=self.on_off_text_conversion(self.e_stop), pos=[sw_header_x_pos, e_stop_y_pos], width=sw_e_stop_width, height=sw_e_stop_height, tag=self.tag_e_stop, enabled=True, callback=self.e_stop_callback)
            dpg.bind_item_theme(self.tag_e_stop, GUI_constants.THEME_BTN_DISABLED_RED)
            dpg.bind_item_font(self.tag_e_stop, GUI_constants.FONT_BIG)
        
        with dpg.child_window(width=sw_width, height=dpg.get_viewport_client_height() - (e_stop_window_height + self.border_size), tag="status_window") as status_window:
            
            sw_logo_width = sw_width - 2*sw_header_x_pos
            sw_logo_height = int(sw_logo_width/3)

            sw_img_border_spacing = 4

            with dpg.child_window(width=sw_logo_width + sw_img_border_spacing, height=sw_logo_height + sw_img_border_spacing, no_scrollbar=True, no_scroll_with_mouse=True) as logo_window:
                dpg.add_image("logo_tag", pos=[int(sw_img_border_spacing/2), int(sw_img_border_spacing/2)], height=sw_logo_height, width=sw_logo_width)
            sw_y_pos += sw_logo_height + 20

            # Main Name
            dpg.add_button(label='PMR Controller', pos=[0, sw_y_pos], tag="Controller_Name", width=sw_width)
            dpg.bind_item_font("Controller_Name", GUI_constants.FONT_BIG)
            dpg.bind_item_theme("Controller_Name", GUI_constants.THEME_BTN_TRANSPARENT)
            sw_y_pos += sw_y_step

            with dpg.group(pos=[0, sw_y_pos]):
                with dpg.drawlist(width=sw_width, height=2):
                    dpg.draw_line((sw_header_x_pos, 0), (sw_width-sw_header_x_pos, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)
            sw_y_pos += 10

            #------------------------------- System Status ------------------------------------
            # This shows whether the system as a whole is functioning correctly and provides a summary
            dpg.add_text('System Status', pos=[sw_header_x_pos, sw_y_pos], tag="System_Status_Text")
            dpg.bind_item_font("System_Status_Text", GUI_constants.FONT_MEDIUM)
            sw_y_pos += sw_y_step

            dpg.add_text('System Assesment', pos=[sw_text_x_pos, sw_y_pos], tag="System_Assesment_Text")
            dpg.add_button(label=str(self.system_assesment), pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="System_Assesment_Button", enabled=False)
            dpg.bind_item_theme("System_Assesment_Button", GUI_constants.THEME_BTN_DISABLED)
            sw_y_pos += sw_y_step

            #------------------------------- Component Status ------------------------------------
            # This lists whether certain components are connected properly and enabled
            # Main Label
            dpg.add_text('Component Status', pos=[sw_header_x_pos, sw_y_pos], tag="Component_Status_Text")
            dpg.bind_item_font("Component_Status_Text", GUI_constants.FONT_MEDIUM)
            sw_y_pos += sw_y_step
            
            # Each Systems status below
            for component in self.GUI_elements:
                component.build_GUI_status(sw_text_x_pos, sw_value_x_pos, sw_y_pos, sw_button_width, sw_button_height)
                sw_y_pos += sw_y_step
            
            #------------------------------- Control System Status ------------------------------------
            # Main Label
            dpg.add_text('Control System', pos=[sw_header_x_pos, sw_y_pos], tag="Control_System_Text")
            dpg.bind_item_font("Control_System_Text", GUI_constants.FONT_MEDIUM)
            sw_y_pos += sw_y_step

            # Each Systems status below (Control System GUI BUILD)
            dpg.add_text('PLACEHOLDER', pos=[sw_text_x_pos, sw_y_pos], tag="Control_System_Text_PLACEHOLDER")
            dpg.add_button(label="PLACEHOLDER", pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="Control_System_Button_PLACEHOLDER", enabled=False)
            dpg.bind_item_theme("Control_System_Button_PLACEHOLDER", GUI_constants.THEME_BTN_DISABLED)
            sw_y_pos += sw_y_step

            #------------------------------- System Settings ------------------------------------
            dpg.add_text('System Settings', pos=[sw_header_x_pos, sw_y_pos], tag="System_Settings_Header")
            dpg.bind_item_font("System_Settings_Header", GUI_constants.FONT_MEDIUM)
            sw_y_pos += sw_y_step

            dpg.add_text('Logging Status PLACEHOLDER', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Logging")
            dpg.add_button(label='PLACEHOLDER', pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="Show_Logging_Status", enabled=True) # ADD CALLBACK
            dpg.bind_item_theme("Show_Logging_Status", GUI_constants.THEME_BTN_DISABLED)
            sw_y_pos += sw_y_step

            dpg.add_text('Recording Status PLACEHOLDER', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Recording")
            dpg.add_button(label='PLACEHOLDER', pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="Show_Oil_Flow_Rig_Run_Time", enabled=True) # ADD CALLBACK
            dpg.bind_item_theme("Show_Oil_Flow_Rig_Run_Time", GUI_constants.THEME_BTN_DISABLED)
            sw_y_pos += sw_y_step

    def build_menu_bar(self):
        """
        Build the menu bar at the top of the program
        """
        
        with dpg.menu_bar():
            
            with dpg.menu(label="File"):
                dpg.add_menu_item(label="Exit", callback=dpg.stop_dearpygui)

            with dpg.menu(label="Settings"):
                dpg.add_text("Current Settings: " + 'Unknown') # Says whether current settings are saved or unsaved
                dpg.add_menu_item(label="Save Settings")
                dpg.add_menu_item(label="Load Settings")
                
                
            
            with dpg.menu(label="Recording"):
                dpg.add_text("Recording Status: " + 'Unknown')
                dpg.add_menu_item(label="Start Recording")
                dpg.add_menu_item(label="Stop Recording")

            with dpg.menu(label="View"):
                dpg.add_menu_item(label="Toggle Fullscreen", callback=lambda:dpg.toggle_viewport_fullscreen())

            with dpg.menu(label="Test"):
                dpg.add_menu_item(label="Option 1")
                dpg.add_menu_item(label="Option 2", check=True)
                dpg.add_menu_item(label="Option 3", check=True, default_value=True)

                with dpg.child_window(height=60, autosize_x=True, delay_search=True):
                    for i in range(10):
                        dpg.add_text(f"Scolling Text{i}")

                dpg.add_slider_float(label="Slider Float")
                dpg.add_input_int(label="Input Int")
                dpg.add_combo(("Yes", "No", "Maybe"), label="Combo")

            with dpg.menu(label="DPG Resources"):
                dpg.add_menu_item(label="Show About", callback=lambda:dpg.show_tool(dpg.mvTool_About))
                dpg.add_menu_item(label="Show Metrics", callback=lambda:dpg.show_tool(dpg.mvTool_Metrics))
                dpg.add_menu_item(label="Show Documentation", callback=lambda:dpg.show_tool(dpg.mvTool_Doc))
                dpg.add_menu_item(label="Show Debug", callback=lambda:dpg.show_tool(dpg.mvTool_Debug))
                dpg.add_menu_item(label="Show Style Editor", callback=lambda:dpg.show_tool(dpg.mvTool_Style))
                dpg.add_menu_item(label="Show Font Manager", callback=lambda:dpg.show_tool(dpg.mvTool_Font))
                dpg.add_menu_item(label="Show Item Registry", callback=lambda:dpg.show_tool(dpg.mvTool_ItemRegistry))
                dpg.add_menu_item(label="Show Stack Tool", callback=lambda:dpg.show_tool(dpg.mvTool_Stack))

    def build_overview_measurement(self):
        """
        builds the overview and measurements section in the overview tab
        """
        #---------------------------------------------------------------------------------------------------
        #   Overview Tab Measurements and Limits Section
        #---------------------------------------------------------------------------------------------------
        
        to_width = 460
        to_height = self.window_height

        to_header_x_pos = 10 # Header Label X position
        to_text_x_pos = 15 # Text Label
        
        to_button_height = 40 # Height of value readouts
        to_button_width = 100 # Width of value readouts
        
        to_checkbox_width = 20
        to_checkbox_height = 20

        to_limit_width = 100
        to_limit_height = 20

        to_measurement_x_pos = to_width - to_button_width - to_limit_width - to_checkbox_width - 2*to_text_x_pos
        to_checkbox_x_pos = to_width - to_checkbox_width - 2*to_text_x_pos
        to_limit_x_pos = to_width - to_limit_width - to_checkbox_width - 2*to_text_x_pos

        to_y_pos = 0 # Status window Y position to keep track where to place GUI elements
        to_y_step = 10 + to_button_height
        self.to_y_step = to_y_step # Needed for resize callback so needs to be class-level scope


        dpg.add_text('Measurements and Limits', pos=[to_header_x_pos, 40], tag="Measurements_and_Limits")
        dpg.bind_item_font("Measurements_and_Limits", GUI_constants.FONT_MEDIUM)

        with dpg.child_window(pos=[self.border_size, self.menu_bar_size + 80], width=to_width, height=to_height, border=False, tag="Overview_Measurement_Window"):
            dpg.add_separator()
            
            to_y_pos += 10
            dpg.add_text('Measurements: ', pos=[210, to_y_pos])
            dpg.add_text('Limit Values: ', pos=[300, to_y_pos])
            dpg.add_text('Enable Limits: ', pos=[400, to_y_pos])
            dpg.add_text('Upper', pos=[350, to_y_pos - 10])
            dpg.add_text('Lower', pos=[350, to_y_pos + 10])
            to_y_pos += to_y_step

            dpg.add_text('Example Measurement [Unit]', pos=[to_text_x_pos, to_y_pos+5])

            # Measurement Readout
            dpg.add_button(label='PLACEHOLDER', pos=[to_measurement_x_pos, to_y_pos], width=to_button_width, height=to_button_height, tag="Tab_Overview_Example_Measurement_Button", enabled=False)
            dpg.bind_item_theme("Tab_Overview_Example_Measurement_Button", GUI_constants.THEME_BTN_DISABLED_WHITE)
            dpg.bind_item_font("Tab_Overview_Example_Measurement_Button", GUI_constants.FONT_SMALL)

            # Checkbox
            dpg.add_checkbox(default_value=False, pos=[to_checkbox_x_pos, to_y_pos], tag="Tab_Overview_Example_Measurement_Checkbox")
            dpg.bind_item_theme("Tab_Overview_Example_Measurement_Checkbox", GUI_constants.THEME_BORDER)
            
            # Limit Entries
            dpg.add_drag_float(format='%.1f', min_value=0, pos=[to_limit_x_pos, to_y_pos], width=to_limit_width, tag="Tab_Overview_Example_Limit_Upper")
            dpg.add_drag_float(format='%.1f', min_value=0, pos=[to_limit_x_pos, to_y_pos + 20], width=to_limit_width, tag="Tab_Overview_Example_Limit_Lower")
            dpg.bind_item_font("Tab_Overview_Example_Limit_Upper", GUI_constants.FONT_SMALL)
            dpg.bind_item_font("Tab_Overview_Example_Limit_Lower", GUI_constants.FONT_SMALL)
            
            to_y_pos += to_y_step

    def build_tabs(self):
        """
        Builds the Tabs for each thing in the PMR Reactor
        """
        # Main Tab
        with dpg.child_window(pos=[self.sw_width + self.border_size, self.menu_bar_size], autosize_x=True, autosize_y=True, border=True, tag="Main_Tabs"):
            with dpg.tab_bar(label="Main_Tabs", reorderable=True, tag='Main_Tabs_Bar'):

                with dpg.tab(label=" Overview ", tag="Tab_Overview"):
                    self.build_overview_measurement()
                    

    def build(self) -> None:
        """
        Actually Builds the GUI
        """
        # Add all the textures that need to be in the GUI
        self.create_texture_registry()

        # Set Resize callback
        dpg.set_viewport_resize_callback(self.resize_callback)

        # Build the Menu bar
        self.build_menu_bar()

        # Build the status window
        self.build_status_window()
        
        #------------------------------- Main Power ------------------------------------
        #self.build_tabs()
        
        
        with dpg.child_window(pos=[310,0], autosize_x=True, autosize_y=True, border=True, tag="Window_Main_Tabs"):
            with dpg.tab_bar(label="Main_Tabs", reorderable=True, tag='Main_Tabs_Bar'):

                with dpg.tab(label=" Monitoring ", tag="Tab_Monitoring"):
                    dpg.add_text('Measurements and Limits', pos=[10, 40], tag="Measurements_and_Limits")
                    dpg.bind_item_font("Measurements_and_Limits", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10,80], width=460, height=500, border=False, tag="Window_1_Monitoring"):
                        dpg.add_separator()
                        stp = 45
                        posy = 40
                        dpg.add_text('Measurement                  Limits', pos=[195, 10])

                        dpg.add_text('Oil Flow Mass [L/h]', pos=[15, posy+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy], width=100, height=40, tag="Btn_Monitoring_Oil_Flow_Mass", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Oil_Flow_Mass", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy], callback= lambda: dpg.set_value("Flag_F1_Upper_Limit", dpg.get_value("Flag_Oil_Flow_Mass_Upper_Limit")), tag="Flag_Oil_Flow_Mass_Upper_Limit")
                        dpg.bind_item_theme("Flag_Oil_Flow_Mass_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy], width=100, tag="Oil_Flow_Mass_Upper_Limit", user_data="Oil_Flow_Mass_Upper_Limit", callback= lambda: dpg.set_value("F1_Upper_Limit", dpg.get_value("Oil_Flow_Mass_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+20], callback= lambda: dpg.set_value("Flag_F1_Lower_Limit", dpg.get_value("Flag_Oil_Flow_Mass_Lower_Limit")), tag="Flag_Oil_Flow_Mass_Lower_Limit")
                        dpg.bind_item_theme("Flag_Oil_Flow_Mass_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+20], width=100, tag="Oil_Flow_Mass_Lower_Limit", user_data="Oil_Flow_Mass_Lower_Limit", callback= lambda: dpg.set_value("F1_Lower_Limit", dpg.get_value("Oil_Flow_Mass_Lower_Limit")))
                        dpg.bind_item_font("Flag_Oil_Flow_Mass_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Oil_Flow_Mass_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Oil_Flow_Mass_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Oil_Flow_Mass_Lower_Limit", GUI_constants.FONT_SMALL)
                        
                        dpg.add_text('Air Flow Mass [NL/s]', pos=[15, posy+stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+stp], width=100, height=40, tag="Btn_Monitoring_Air_Flow_Mass", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Air_Flow_Mass", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+stp], callback= lambda: dpg.set_value("Flag_F2_Upper_Limit", dpg.get_value("Flag_Air_Flow_Mass_Upper_Limit")), tag="Flag_Air_Flow_Mass_Upper_Limit")
                        dpg.bind_item_theme("Flag_Air_Flow_Mass_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+stp], width=100, tag="Air_Flow_Mass_Upper_Limit", user_data="Air_Flow_Mass_Upper_Limit", callback= lambda: dpg.set_value("F2_Upper_Limit", dpg.get_value("Air_Flow_Mass_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+stp+20], callback= lambda: dpg.set_value("Flag_F2_Lower_Limit", dpg.get_value("Flag_Air_Flow_Mass_Lower_Limit")), tag="Flag_Air_Flow_Mass_Lower_Limit")
                        dpg.bind_item_theme("Flag_Air_Flow_Mass_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+stp+20], width=100, tag="Air_Flow_Mass_Lower_Limit", user_data="Air_Flow_Mass_Lower_Limit", callback= lambda: dpg.set_value("F2_Lower_Limit", dpg.get_value("Air_Flow_Mass_Lower_Limit")))
                        dpg.bind_item_font("Flag_Air_Flow_Mass_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Air_Flow_Mass_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Air_Flow_Mass_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Air_Flow_Mass_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Inlet Pressure [psig]', pos=[15, posy+2*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+2*stp], width=100, height=40, tag="Btn_Monitoring_Inlet_Pressure", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Inlet_Pressure", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+2*stp], callback= lambda: dpg.set_value("Flag_P1_Upper_Limit", dpg.get_value("Flag_Inlet_Pressure_Upper_Limit")), tag="Flag_Inlet_Pressure_Upper_Limit")
                        dpg.bind_item_theme("Flag_Inlet_Pressure_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+2*stp], width=100, tag="Inlet_Pressure_Upper_Limit", user_data="Inlet_Pressure_Upper_Limit", callback= lambda: dpg.set_value("P1_Upper_Limit", dpg.get_value("Inlet_Pressure_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+2*stp+20], callback= lambda: dpg.set_value("Flag_P1_Lower_Limit", dpg.get_value("Flag_Inlet_Pressure_Lower_Limit")), tag="Flag_Inlet_Pressure_Lower_Limit")
                        dpg.bind_item_theme("Flag_Inlet_Pressure_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+2*stp+20], width=100, tag="Inlet_Pressure_Lower_Limit", user_data="Inlet_Pressure_Lower_Limit", callback= lambda: dpg.set_value("P1_Lower_Limit", dpg.get_value("Inlet_Pressure_Lower_Limit")))
                        dpg.bind_item_font("Flag_Inlet_Pressure_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Inlet_Pressure_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Inlet_Pressure_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Inlet_Pressure_Lower_Limit", GUI_constants.FONT_SMALL)					

                        dpg.add_text('Inlet Temperature [°C]', pos=[15, posy+3*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+3*stp], width=100, height=40, tag="Btn_Monitoring_Inlet_Temperature", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Inlet_Temperature", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+3*stp], callback= lambda: dpg.set_value("Flag_T2_Upper_Limit", dpg.get_value("Flag_Inlet_Temperature_Upper_Limit")), tag="Flag_Inlet_Temperature_Upper_Limit")
                        dpg.bind_item_theme("Flag_Inlet_Temperature_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+3*stp], width=100, tag="Inlet_Temperature_Upper_Limit", user_data="Inlet_Temperature_Upper_Limit", callback= lambda: dpg.set_value("T2_Upper_Limit", dpg.get_value("Inlet_Temperature_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+3*stp+20], callback= lambda: dpg.set_value("Flag_T2_Lower_Limit", dpg.get_value("Flag_Inlet_Temperature_Lower_Limit")), tag="Flag_Inlet_Temperature_Lower_Limit")
                        dpg.bind_item_theme("Flag_Inlet_Temperature_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+3*stp+20], width=100, tag="Inlet_Temperature_Lower_Limit", user_data="Inlet_Temperature_Lower_Limit", callback= lambda: dpg.set_value("T2_Lower_Limit", dpg.get_value("Inlet_Temperature_Lower_Limit")))
                        dpg.bind_item_font("Flag_Inlet_Temperature_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Inlet_Temperature_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Inlet_Temperature_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Inlet_Temperature_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Outlet Pressure [psig]', pos=[15, posy+4*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+4*stp], width=100, height=40, tag="Btn_Monitoring_Outlet_Pressure", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Outlet_Pressure", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+4*stp], callback= lambda: dpg.set_value("Flag_P2_Upper_Limit", dpg.get_value("Flag_Outlet_Pressure_Upper_Limit")), tag="Flag_Outlet_Pressure_Upper_Limit")
                        dpg.bind_item_theme("Flag_Outlet_Pressure_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+4*stp], width=100, tag="Outlet_Pressure_Upper_Limit", user_data="Outlet_Pressure_Upper_Limit", callback= lambda: dpg.set_value("P2_Upper_Limit", dpg.get_value("Outlet_Pressure_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+4*stp+20], callback= lambda: dpg.set_value("Flag_P2_Lower_Limit", dpg.get_value("Flag_Outlet_Pressure_Lower_Limit")), tag="Flag_Outlet_Pressure_Lower_Limit")
                        dpg.bind_item_theme("Flag_Outlet_Pressure_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+4*stp+20], width=100, tag="Outlet_Pressure_Lower_Limit", user_data="Outlet_Pressure_Lower_Limit", callback= lambda: dpg.set_value("P2_Lower_Limit", dpg.get_value("Outlet_Pressure_Lower_Limit")))
                        dpg.bind_item_font("Flag_Outlet_Pressure_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Outlet_Pressure_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Outlet_Pressure_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Outlet_Pressure_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Outlet Temperature [°C]', pos=[15, posy+5*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+5*stp], width=100, height=40, tag="Btn_Monitoring_Outlet_Temperature", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Outlet_Temperature", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+5*stp], callback= lambda: dpg.set_value("Flag_T3_Upper_Limit", dpg.get_value("Flag_Outlet_Temperature_Upper_Limit")), tag="Flag_Outlet_Temperature_Upper_Limit")
                        dpg.bind_item_theme("Flag_Outlet_Temperature_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+5*stp], width=100, tag="Outlet_Temperature_Upper_Limit", user_data="Outlet_Temperature_Upper_Limit", callback= lambda: dpg.set_value("T3_Upper_Limit", dpg.get_value("Outlet_Temperature_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+5*stp+20], callback= lambda: dpg.set_value("Flag_T3_Lower_Limit", dpg.get_value("Flag_Outlet_Temperature_Lower_Limit")), tag="Flag_Outlet_Temperature_Lower_Limit")
                        dpg.bind_item_theme("Flag_Outlet_Temperature_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0,  min_clamped=True, pos=[320, posy+5*stp+20], width=100, tag="Outlet_Temperature_Lower_Limit", user_data="Outlet_Temperature_Lower_Limit", callback= lambda: dpg.set_value("T3_Lower_Limit", dpg.get_value("Outlet_Temperature_Lower_Limit")))
                        dpg.bind_item_font("Flag_Outlet_Temperature_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Outlet_Temperature_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Outlet_Temperature_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Outlet_Temperature_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Air Flow Acceleration [grms]', pos=[15, posy+8*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+8*stp], width=100, height=40, tag="Btn_Monitoring_Acceleration_1", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Acceleration_1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+8*stp], tag="Flag_Acceleration_1_Upper_Limit")
                        dpg.bind_item_theme("Flag_Acceleration_1_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+8*stp], width=100, tag="Acceleration_1_Upper_Limit", user_data="Acceleration_1_Upper_Limit")
                        dpg.add_checkbox(default_value=False, pos=[293, posy+8*stp+20], tag="Flag_Acceleration_1_Lower_Limit")
                        dpg.bind_item_theme("Flag_Acceleration_1_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+8*stp+20], width=100, tag="Acceleration_1_Lower_Limit", user_data="Acceleration_1_Lower_Limit")
                        dpg.bind_item_font("Flag_Acceleration_1_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Acceleration_1_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Acceleration_1_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Acceleration_1_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Oil Flow Acceleration [grms]', pos=[15, posy+9*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+9*stp], width=100, height=40, tag="Btn_Monitoring_Acceleration_2", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Acceleration_2", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+9*stp], tag="Flag_Acceleration_2_Upper_Limit")
                        dpg.bind_item_theme("Flag_Acceleration_2_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+9*stp], width=100, tag="Acceleration_2_Upper_Limit", user_data="Acceleration_2_Upper_Limit")
                        dpg.add_checkbox(default_value=False, pos=[293, posy+9*stp+20], tag="Flag_Acceleration_2_Lower_Limit")
                        dpg.bind_item_theme("Flag_Acceleration_2_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.1f', min_value=0, min_clamped=True, pos=[320, posy+9*stp+20], width=100, tag="Acceleration_2_Lower_Limit", user_data="Acceleration_2_Lower_Limit")
                        dpg.bind_item_font("Flag_Acceleration_2_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Acceleration_2_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Acceleration_2_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Acceleration_2_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Motor-Pump Speed [rpm]', pos=[15, posy+6*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+6*stp], width=100, height=40, tag="Btn_Monitoring_Motor-Pump_Speed", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Motor-Pump_Speed", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+6*stp], callback= lambda: dpg.set_value("Flag_Monitoring_Pump_Combo_Upper_Limit", dpg.get_value("Flag_Motor-Pump_Speed_Upper_Limit")), tag="Flag_Motor-Pump_Speed_Upper_Limit")
                        dpg.bind_item_theme("Flag_Motor-Pump_Speed_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.0f', step=10, min_value=0, min_clamped=True, pos=[320, posy+6*stp], width=100, tag="Motor-Pump_Speed_Upper_Limit", user_data="Motor-Pump_Speed_Upper_Limit", callback=lambda: dpg.set_value("Monitoring_Pump_Combo_Upper_Limit", dpg.get_value("Motor-Pump_Speed_Upper_Limit")))
                        dpg.add_checkbox(default_value=False, pos=[293, posy+6*stp+20], callback= lambda: dpg.set_value("Flag_Monitoring_Pump_Combo_Lower_Limit", dpg.get_value("Flag_Motor-Pump_Speed_Lower_Limit")), tag="Flag_Motor-Pump_Speed_Lower_Limit")
                        dpg.bind_item_theme("Flag_Motor-Pump_Speed_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.0f', step=10,  min_value=0, min_clamped=True, pos=[320, posy+6*stp+20], width=100, tag="Motor-Pump_Speed_Lower_Limit", user_data="Motor-Pump_Speed_Lower_Limit", callback=lambda: dpg.set_value("Monitoring_Pump_Combo_Lower_Limit", dpg.get_value("Motor-Pump_Speed_Lower_Limit")))
                        dpg.bind_item_font("Flag_Motor-Pump_Speed_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Motor-Pump_Speed_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Motor-Pump_Speed_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Motor-Pump_Speed_Lower_Limit", GUI_constants.FONT_SMALL)

                        dpg.add_text('Motor-Pump Torque [%]', pos=[15, posy+7*stp+5])
                        dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+7*stp], width=100, height=40, tag="Btn_Monitoring_Motor-Pump_Torque", enabled=False)
                        dpg.bind_item_theme("Btn_Monitoring_Motor-Pump_Torque", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_checkbox(default_value=False, pos=[293, posy+7*stp], tag="Flag_Motor-Pump_Torque_Upper_Limit")
                        dpg.bind_item_theme("Flag_Motor-Pump_Torque_Upper_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Upper", format='%.0f', step=10, min_clamped=True, min_value=0, pos=[320, posy+7*stp], width=100, tag="Motor-Pump_Torque_Upper_Limit", user_data="Motor-Pump_Torque_Upper_Limit")
                        dpg.add_checkbox(default_value=False, pos=[293, posy+7*stp+20], tag="Flag_Motor-Pump_Torque_Lower_Limit")
                        dpg.bind_item_theme("Flag_Motor-Pump_Torque_Lower_Limit", GUI_constants.THEME_BORDER)
                        dpg.add_input_float(label="Lower", format='%.0f', step=10, min_clamped=True, min_value=0, pos=[320, posy+7*stp+20], width=100, tag="Motor-Pump_Torque_Lower_Limit", user_data="Motor-Pump_Torque_Lower_Limit")
                        dpg.bind_item_font("Flag_Motor-Pump_Torque_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Motor-Pump_Torque_Upper_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Flag_Motor-Pump_Torque_Lower_Limit", GUI_constants.FONT_SMALL)
                        dpg.bind_item_font("Motor-Pump_Torque_Lower_Limit", GUI_constants.FONT_SMALL)

                    dpg.add_text('MetalSCAN Measurements and Limits', pos=[10, 580], tag="MetalSCAN_Measurements_and_Limits")
                    dpg.bind_item_font("MetalSCAN_Measurements_and_Limits", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10,620], width=460, height=140, border=False, tag="Window_3_Monitoring"):
                        dpg.add_separator()
                        with dpg.tab_bar(label="Monitoring_Tabs_W3", reorderable=True, tag='Monitoring_Tabs_W3'):
                            with dpg.tab(label=' Test (1/4") ', tag="MS_1"):
                                stp = 45
                                posy = 45
                                dpg.add_text('Ferrous Counts', pos=[15, posy+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy], width=100, height=40, tag="Btn_MS_1_Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_1_Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy], tag="Flag_MS_1_Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_1_Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy], width=100, tag="MS_1_Ferrous_Counts_Upper_Limit", user_data="MS_1_Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+20], tag="Flag_MS_1_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_1_Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+20], width=100, tag="MS_1_Ferrous_Counts_Lower_Limit", user_data="MS_1_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_1_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_1_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_1_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_1_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                
                                dpg.add_text('Non-Ferrous Counts', pos=[15, posy+stp+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+stp], width=100, height=40, tag="Btn_MS_1_Non-Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_1_Non-Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp], tag="Flag_MS_1_Non-Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_1_Non-Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp], width=100, tag="MS_1_Non-Ferrous_Counts_Upper_Limit", user_data="MS_1_Non-Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp+20], tag="Flag_MS_1_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_1_Non-Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp+20], width=100, tag="MS_1_Non-Ferrous_Counts_Lower_Limit", user_data="MS_1_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_1_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_1_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_1_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_1_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)

                            with dpg.tab(label=' Test (3/4") ', tag="MS_3"):
                                stp = 45
                                posy = 45
                                dpg.add_text('Ferrous Counts', pos=[15, posy+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy], width=100, height=40, tag="Btn_MS_3_Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_3_Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy], tag="Flag_MS_3_Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_3_Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy], width=100, tag="MS_3_Ferrous_Counts_Upper_Limit", user_data="MS_3_Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+20], tag="Flag_MS_3_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_3_Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+20], width=100, tag="MS_3_Ferrous_Counts_Lower_Limit", user_data="MS_3_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_3_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_3_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_3_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_3_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                
                                dpg.add_text('Non-Ferrous Counts', pos=[15, posy+stp+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+stp], width=100, height=40, tag="Btn_MS_3_Non-Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_3_Non-Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp], tag="Flag_MS_3_Non-Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_3_Non-Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp], width=100, tag="MS_3_Non-Ferrous_Counts_Upper_Limit", user_data="MS_3_Non-Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp+20], tag="Flag_MS_3_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_3_Non-Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp+20], width=100, tag="MS_3_Non-Ferrous_Counts_Lower_Limit", user_data="MS_3_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_3_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_3_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_3_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_3_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)

                            with dpg.tab(label=' Test (3/8") ', tag="MS_2"):
                                stp = 45
                                posy = 45
                                dpg.add_text('Ferrous Counts', pos=[15, posy+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy], width=100, height=40, tag="Btn_MS_2_Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_2_Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy], tag="Flag_MS_2_Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_2_Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy], width=100, tag="MS_2_Ferrous_Counts_Upper_Limit", user_data="MS_2_Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+20], tag="Flag_MS_2_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_2_Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+20], width=100, tag="MS_2_Ferrous_Counts_Lower_Limit", user_data="MS_2_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_2_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_2_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_2_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_2_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                
                                dpg.add_text('Non-Ferrous Counts', pos=[15, posy+stp+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+stp], width=100, height=40, tag="Btn_MS_2_Non-Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_2_Non-Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp], tag="Flag_MS_2_Non-Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_2_Non-Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp], width=100, tag="MS_2_Non-Ferrous_Counts_Upper_Limit", user_data="MS_2_Non-Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp+20], tag="Flag_MS_2_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_2_Non-Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp+20], width=100, tag="MS_2_Non-Ferrous_Counts_Lower_Limit", user_data="MS_2_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_2_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_2_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_2_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_2_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)

                            with dpg.tab(label=' Support (3/8") ', tag="MS_4", show=False):
                                stp = 45
                                posy = 45
                                dpg.add_text('Ferrous Counts', pos=[15, posy+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy], width=100, height=40, tag="Btn_MS_4_Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_4_Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy], tag="Flag_MS_4_Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_4_Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy], width=100, tag="MS_4_Ferrous_Counts_Upper_Limit", user_data="MS_4_Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+20], tag="Flag_MS_4_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_4_Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+20], width=100, tag="MS_4_Ferrous_Counts_Lower_Limit", user_data="MS_4_Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_4_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_4_Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_4_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_4_Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                
                                dpg.add_text('Non-Ferrous Counts', pos=[15, posy+stp+5])
                                dpg.add_button(label=dpg.get_value("99"), pos=[190, posy+stp], width=100, height=40, tag="Btn_MS_4_Non-Ferrous_Counts", enabled=False)
                                dpg.bind_item_theme("Btn_MS_4_Non-Ferrous_Counts", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp], tag="Flag_MS_4_Non-Ferrous_Counts_Upper_Limit")
                                dpg.bind_item_theme("Flag_MS_4_Non-Ferrous_Counts_Upper_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp], width=100, tag="MS_4_Non-Ferrous_Counts_Upper_Limit", user_data="MS_4_Non-Ferrous_Counts_Upper_Limit")
                                dpg.add_checkbox(default_value=False, pos=[293, posy+stp+20], tag="Flag_MS_4_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_theme("Flag_MS_4_Non-Ferrous_Counts_Lower_Limit", GUI_constants.THEME_BORDER)
                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[320, posy+stp+20], width=100, tag="MS_4_Non-Ferrous_Counts_Lower_Limit", user_data="MS_4_Non-Ferrous_Counts_Lower_Limit")
                                dpg.bind_item_font("Flag_MS_4_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_4_Non-Ferrous_Counts_Upper_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("Flag_MS_4_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)
                                dpg.bind_item_font("MS_4_Non-Ferrous_Counts_Lower_Limit", GUI_constants.FONT_SMALL)

                    with dpg.child_window(pos=[480,40], autosize_x=True, autosize_y=True, border=False, tag="Window_Monitoring_Control"):
                        with dpg.tab_bar(label="Measurements_Tabs", reorderable=True, tag='Measurements_Tabs_Bar'):

                            with dpg.tab(label=" Measurements ", tag="Tab_Measurements"):	
                                dpg.add_text('Measurements', pos=[5, 25], tag="Monitoring_Measurements")
                                dpg.bind_item_font("Monitoring_Measurements", GUI_constants.FONT_MEDIUM)
                                with dpg.child_window(pos=[5,55], autosize_x=True, height=450, border=False, tag="Window_4_Monitoring"):
                                    #dpg.add_separator()
                                    with dpg.child_window(autosize_x=True, autosize_y=True, border=True):
                                        with dpg.tab_bar(label="Monitoring_Tabs_W4", reorderable=True, tag='Monitoring_Tabs_W4'):
                                            with dpg.tab(label=' Temperature ', tag="Plot_Temperature_Tab"):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Temperature") as plot_1:
                                                    
                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_1_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Temperature [°C]", tag="plot_1_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_1_x_axis", 0, 50)
                                                    dpg.set_axis_limits("plot_1_y_axis", -1, 120)
                                                    
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test Inlet", parent="plot_1_y_axis", tag="Temperature_Inlet_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test Outlet", parent="plot_1_y_axis", tag="Temperature_Outlet_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G1T1", parent="plot_1_y_axis", tag="Temperature_G1_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G2T1", parent="plot_1_y_axis", tag="Temperature_G2_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G3T1", parent="plot_1_y_axis", tag="Temperature_G3_Series")
                                            dpg.bind_item_theme(plot_1, GUI_constants.THEME_PLOT)

                                            with dpg.tab(label=' Pressure ', tag="Plot_Pressure_Tab"):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Pressure") as plot_2:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_2_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Pressure [psig]", tag="plot_2_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_2_x_axis", 0, 100)
                                                    dpg.set_axis_limits("plot_2_y_axis", -1, 50)
                                                    
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test Inlet", parent="plot_2_y_axis", tag="Pressure_Inlet_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test Outlet", parent="plot_2_y_axis", tag="Pressure_Outlet_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G1P1", parent="plot_2_y_axis", tag="Pressure_G1_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G2P1", parent="plot_2_y_axis", tag="Pressure_G2_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Test G3P1", parent="plot_2_y_axis", tag="Pressure_G3_Series")
                                            dpg.bind_item_theme(plot_2, GUI_constants.THEME_PLOT)

                                            with dpg.tab(label=' Speed ', tag="Plot_Speed_Tab"):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Speed") as plot_4:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_4_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Speed [rpm]", tag="plot_4_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_4_x_axis", 0, 1000)
                                                    dpg.set_axis_limits("plot_4_y_axis", -1, 2000)

                                                    dpg.add_line_series(Empty_array, Empty_array, label="Motor-Pump Speed", parent="plot_4_y_axis", tag="Motor-Pump_Speed_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Particle Pump Speed", parent="plot_4_y_axis", tag="Particle_Pump_Speed_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Particle Injection Speed", parent="plot_4_y_axis", tag="Particle_Motor_Speed_Series")
                                            dpg.bind_item_theme(plot_4, GUI_constants.THEME_PLOT)

                                            with dpg.tab(label=' Torque ', tag="Plot_Torque_Tab"):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Torque") as plot_5:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_5_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Motor Torque [% Max]", tag="plot_5_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_5_x_axis", 0, 1000)
                                                    dpg.set_axis_limits("plot_5_y_axis", -1, 30)

                                                    dpg.add_line_series(Empty_array, Empty_array, label="Motor-Pump Torque", parent="plot_5_y_axis", tag="Motor-Pump_Torque_Series")
                                            dpg.bind_item_theme(plot_5, GUI_constants.THEME_PLOT)

                                            with dpg.tab(label=' Flow ', tag="Plot_Flow_Tab"):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Flow") as plot_6:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_6_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Air Flow Rate [NL/min]", tag="plot_6_y1_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Oil Flow Rate [L/min]", tag="plot_6_y2_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_6_x_axis", 0, 1000)
                                                    dpg.set_axis_limits("plot_6_y1_axis", 0, 26)
                                                    dpg.set_axis_limits("plot_6_y2_axis", 0, 20000)

                                                    dpg.add_line_series(Empty_array, Empty_array, label="Air Flow", parent="plot_6_y1_axis", tag="Air_Flow_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Oil Flow", parent="plot_6_y2_axis", tag="Oil_Flow_Series")
                                            dpg.bind_item_theme(plot_6, GUI_constants.THEME_PLOT)

                                            with dpg.tab(label=' Vibration ', tag="Plot_Vibration_Tab", show=True):
                                                with dpg.plot(width=-1, height=-1, tag="Plot_Monitoring_Measurements_Vibration") as plot_7:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Sample Number", tag="plot_7_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Raw Acceleration [V]", tag="plot_7_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.set_axis_limits("plot_7_x_axis", 0, 22000)
                                                    dpg.set_axis_limits("plot_7_y_axis", -20, 20)
                                                    
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Accelerometer #1 (Air)", parent="plot_7_y_axis", tag="Acceleration_1_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label="Accelerometer #2 (Oil)", parent="plot_7_y_axis", tag="Acceleration_2_Series")
                                            dpg.bind_item_theme(plot_7, GUI_constants.THEME_PLOT)

                                dpg.add_text('MetalSCAN Counts', pos=[5, 505], tag="Monitoring_MetalSCAN_Counts")
                                dpg.bind_item_font("Monitoring_MetalSCAN_Counts", GUI_constants.FONT_MEDIUM)
                                with dpg.child_window(pos=[5,535], autosize_x=True, height=415, border=False, tag="Window_5_Monitoring"):
                                    #dpg.add_separator()
                                    with dpg.child_window(autosize_x=True, autosize_y=True, border=True):
                                        with dpg.tab_bar(label="Monitoring_Tabs_W5", reorderable=True, tag='Monitoring_Tabs_W5'):
                                            with dpg.tab(label=' Counts ', tag="Plot_Counts_Tab"):
                                                with dpg.plot(crosshairs=True, width=-1, height=-1, tag="Plot_Monitoring_Measurements_Counts") as plot_10:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_10_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Counts", tag="plot_10_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_10_x_axis", 0, 1000)
                                                    dpg.set_axis_limits("plot_10_y_axis", 0, 500)
                                                    
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (1/4") - Fe', parent="plot_10_y_axis", tag="MS_1_Fe_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/4") - Fe', parent="plot_10_y_axis", tag="MS_2_Fe_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/8") - Fe', parent="plot_10_y_axis", tag="MS_3_Fe_Counts_Series")
                                                    # dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Support (3/8") - Fe', parent="plot_10_y_axis", tag="MetalSCAN_Support_3_8-Fe_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (1/4") - NFe', parent="plot_10_y_axis", tag="MS_1_NFe_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/4") - NFe', parent="plot_10_y_axis", tag="MS_2_NFe_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/8") - NFe', parent="plot_10_y_axis", tag="MS_3_NFe_Counts_Series")
                                                    # dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Support (3/8") - NFe', parent="plot_10_y_axis", tag="MetalSCAN_Support_3_8-NFe_Series")
                                            dpg.bind_item_theme(plot_10, GUI_constants.THEME_PLOT)	
                                            
                                            with dpg.tab(label=' Rejected Counts ', tag="Plot_Rejected_Counts_Tab"):
                                                with dpg.plot(crosshairs=True, width=-1, height=-1, tag="Plot_Monitoring_Measurements_Rejected_Counts") as plot_11:

                                                    dpg.add_plot_legend(horizontal=False, location=5)

                                                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag="plot_11_x_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    dpg.add_plot_axis(dpg.mvYAxis, label="Rejected Counts", tag="plot_11_y_axis", no_highlight=True, range_fit=True, auto_fit=True)
                                                    # dpg.set_axis_limits("plot_11_x_axis", 0, 1000)
                                                    dpg.set_axis_limits("plot_11_y_axis", 0, 500)
                                                    
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (1/4") - Rejected', parent="plot_11_y_axis", tag="MS_1_Rejected_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/4") - Rejected', parent="plot_11_y_axis", tag="MS_2_Rejected_Counts_Series")
                                                    dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Test (3/8") - Rejected', parent="plot_11_y_axis", tag="MS_3_Rejected_Counts_Series")
                                                    # dpg.add_line_series(Empty_array, Empty_array, label='MetalSCAN Support (3/8") - Rejected', parent="plot_11_y_axis", tag="MetalSCAN_Support_3_8-Rejected_Series")
                                            dpg.bind_item_theme(plot_11, GUI_constants.THEME_PLOT)

                                        # with dpg.tab(label=' Particle Mass ', tag="Plot_Particle_Mass_Tab", show=False):
                                        # 	pass

                                        # with dpg.tab(label=' Test (1/4") Sizing ', tag="Plot_Test_1_4_Sizing_Tab", show=False):
                                        # 	pass
                                        
                                        # with dpg.tab(label=' Test (3/8") Sizing ', tag="Plot_Test_3_8_Sizing_Tab", show=False):
                                        # 	pass
                    
                            with dpg.tab(label=" Oil Flow RIG Control ", tag="Tab_Oil Flow RIG Control"):

                                with dpg.child_window(pos=[0, 30], width=-1, height=-1, border=True, tag="Window_1_Manual_Control"):
                                    #dpg.add_image("hmi_bg_tag", pos=[0, 30], width=1100, height=700)
                                    with dpg.child_window(pos=[15, 30], width=180, height=250, border=True, tag="Window_2_Manual_Control"):
                                        with dpg.tab_bar(label="TP_Group_Tabs", reorderable=True, tag='TP_Group_Tabs'):
                                            with dpg.tab(label=" G1 ", tag="Tab_G1", show=True):
                                                posy = 60
                                                dpg.add_text('Measurement        Limits', pos=[15, 35])
                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_G1_T1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G1_T1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[°C]', pos=[125, posy+5], tag="G1_T1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_G1_T1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G1_T1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="G1_T1_Upper_Limit", user_data="G1_T1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_G1_T1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G1_T1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="G1_T1_Lower_Limit", user_data="G1_T1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G1_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G1_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G1_T1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G1_T1_Lower_Limit", GUI_constants.FONT_SMALL)

                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+30], width=100, height=40, tag="Btn_Monitoring_G1_P1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G1_P1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[psi]', pos=[125, posy*2+35], tag="G1_P1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+75], tag="Flag_G1_P1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G1_P1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+75], width=100, tag="G1_P1_Upper_Limit", user_data="G1_P1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+95], tag="Flag_G1_P1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G1_P1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+95], width=100, tag="G1_P1_Lower_Limit", user_data="G1_P1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G1_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G1_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G1_P1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G1_P1_Lower_Limit", GUI_constants.FONT_SMALL)																						

                                            with dpg.tab(label=" G2 ", tag="Tab_G2"):
                                                posy = 60
                                                dpg.add_text('Measurement        Limits', pos=[15, 35])
                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_G2_T1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G2_T1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[°C]', pos=[125, posy+5], tag="G2_T1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_G2_T1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G2_T1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="G2_T1_Upper_Limit", user_data="G2_T1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_G2_T1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G2_T1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="G2_T1_Lower_Limit", user_data="G2_T1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G2_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G2_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G2_T1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G2_T1_Lower_Limit", GUI_constants.FONT_SMALL)

                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+30], width=100, height=40, tag="Btn_Monitoring_G2_P1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G2_P1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[psi]', pos=[125, posy*2+35], tag="G2_P1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+75], tag="Flag_G2_P1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G2_P1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+75], width=100, tag="G2_P1_Upper_Limit", user_data="G2_P1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+95], tag="Flag_G2_P1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G2_P1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+95], width=100, tag="G2_P1_Lower_Limit", user_data="G2_P1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G2_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G2_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G2_P1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G2_P1_Lower_Limit", GUI_constants.FONT_SMALL)

                                            with dpg.tab(label=" G3 ", tag="Tab_G3"):
                                                posy = 60
                                                dpg.add_text('Measurement        Limits', pos=[15, 35])
                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_G3_T1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G3_T1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[°C]', pos=[125, posy+5], tag="G3_T1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_G3_T1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G3_T1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="G3_T1_Upper_Limit", user_data="G3_T1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_G3_T1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G3_T1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="G3_T1_Lower_Limit", user_data="G3_T1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G3_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G3_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G3_T1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G3_T1_Lower_Limit", GUI_constants.FONT_SMALL)

                                                dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+30], width=100, height=40, tag="Btn_Monitoring_G3_P1", enabled=False)
                                                dpg.bind_item_theme("Btn_Monitoring_G3_P1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                                dpg.add_text('[psi]', pos=[125, posy*2+35], tag="G3_P1")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+75], tag="Flag_G3_P1_Upper_Limit")
                                                dpg.bind_item_theme("Flag_G3_P1_Upper_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+75], width=100, tag="G3_P1_Upper_Limit", user_data="G3_P1_Upper_Limit")
                                                dpg.add_checkbox(default_value=False, pos=[10, posy*2+95], tag="Flag_G3_P1_Lower_Limit")
                                                dpg.bind_item_theme("Flag_G3_P1_Lower_Limit", GUI_constants.THEME_BORDER)
                                                dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+95], width=100, tag="G3_P1_Lower_Limit", user_data="G3_P1_Lower_Limit")
                                                dpg.bind_item_font("Flag_G3_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G3_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("Flag_G3_P1_Lower_Limit", GUI_constants.FONT_SMALL)
                                                dpg.bind_item_font("G3_P1_Lower_Limit", GUI_constants.FONT_SMALL)
            
                                            with dpg.tab(label=" G4 ", tag="Tab_G4", show=False):
                                                pass

                                    with dpg.child_window(pos=[15, 660], width=200, height=230, border=True, tag="Window_3_Manual_Control"):
                                        posy = 45
                                        dpg.add_text('Measurement        Limits', pos=[15, 20])
                                        dpg.add_button(label=dpg.get_value("Heater_Process_Value"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_Heater", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_Heater", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[°C]', pos=[125, posy+5], tag="Monitoring_Heater_T1")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_Monitoring_Heater_T1_Upper_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Heater_T1_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="Monitoring_Heater_T1_Upper_Limit", user_data="Monitoring_Heater_T1_Upper_Limit")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_Monitoring_Heater_T1_Lower_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Heater_T1_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="Monitoring_Heater_T1_Lower_Limit", user_data="Monitoring_Heater_T1_Lower_Limit")
                                        dpg.bind_item_font("Flag_Monitoring_Heater_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Heater_T1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_Monitoring_Heater_T1_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Heater_T1_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.add_drag_float(label="", format='%.1f', pos=[10, posy+90], width=90, clamped=True, default_value=18.0, min_value=15.0, max_value=120.0, tag="Set_Heater_T1_Value")
                                        dpg.bind_item_theme("Set_Heater_T1_Value", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Heater_T1_Value", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[100, posy+90], width=90, height=31, enabled=False, tag="Btn_Set_Heater_T1_Value")#, callback=set_heater)
                                        dpg.bind_item_theme("Btn_Set_Heater_T1_Value", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_button(label="ON", pos=[10, posy+135], width=180, height=35, enabled=False, tag="Btn_Toggle_Heater")#, callback=toggle_heater)
                                        dpg.bind_item_theme("Btn_Toggle_Heater", GUI_constants.THEME_BTN_DISABLED_GREEN)												
                                        # dpg.add_button(label="OFF", pos=[55, posy+130], width=135, height=40, enabled=False, tag="Btn_Toggle_Heater_OFF")
                                        # dpg.bind_item_theme("Btn_Toggle_Heater_OFF", GUI_constants.THEME_BTN_DISABLED_RED)

                                    with dpg.child_window(pos=[250, 660], width=200, height=230, border=True, tag="Window_4_Manual_Control"):
                                        dpg.bind_item_theme("Window_4_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        posy = 45
                                        dpg.add_text('Motor-Pump', pos=[50, 0], tag="Label_Motor-Pump")
                                        dpg.bind_item_font("Label_Motor-Pump", GUI_constants.FONT_BOLD)
                                        dpg.add_text('Measurement        Limits', pos=[15, 20])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_Pump_Combo", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_Pump_Combo", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[rpm]', pos=[125, posy+5], tag="Monitoring_Pump_Combo")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], callback= lambda: dpg.set_value("Flag_Motor-Pump_Speed_Upper_Limit", dpg.get_value("Flag_Monitoring_Pump_Combo_Upper_Limit")), tag="Flag_Monitoring_Pump_Combo_Upper_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Pump_Combo_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', step=10, min_value=0, min_clamped=True, pos=[35, posy+45], width=100, tag="Monitoring_Pump_Combo_Upper_Limit", user_data="Monitoring_Pump_Combo_Upper_Limit", callback= lambda: dpg.set_value("Motor-Pump_Speed_Upper_Limit", dpg.get_value("Monitoring_Pump_Combo_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], callback= lambda: dpg.set_value("Flag_Motor-Pump_Speed_Lower_Limit", dpg.get_value("Flag_Monitoring_Pump_Combo_Lower_Limit")), tag="Flag_Monitoring_Pump_Combo_Lower_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Pump_Combo_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', step=10, min_value=0, min_clamped=True, pos=[35, posy+65], width=100, tag="Monitoring_Pump_Combo_Lower_Limit", user_data="Monitoring_Pump_Combo_Lower_Limit", callback= lambda: dpg.set_value("Motor-Pump_Speed_Lower_Limit", dpg.get_value("Monitoring_Pump_Combo_Lower_Limit")))
                                        dpg.bind_item_font("Flag_Monitoring_Pump_Combo_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Pump_Combo_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_Monitoring_Pump_Combo_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Pump_Combo_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.add_drag_int(label="", format='%d', speed=10, pos=[10, posy+90], width=90, clamped=True, default_value=0, min_value=0, max_value=1700, tag="Set_Pump_Combo_Value")
                                        dpg.bind_item_theme("Set_Pump_Combo_Value", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Pump_Combo_Value", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[100, posy+90], width=90, height=31, enabled=False, tag="Btn_Set_Pump_Combo_Value")#, callback=set_pump_combo_speed)
                                        dpg.bind_item_theme("Btn_Set_Pump_Combo_Value", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_button(label="ON", pos=[10, posy+135], width=180, height=35, enabled=False, tag="Btn_Toggle_Pump_Combo")#, callback=toggle_pump_combo)
                                        dpg.bind_item_theme("Btn_Toggle_Pump_Combo", GUI_constants.THEME_BTN_DISABLED_GREEN)												

                                    with dpg.child_window(pos=[450, 160], width=180, height=240, border=True, tag="Window_5_Manual_Control"):
                                        dpg.bind_item_theme("Window_5_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Outlet', pos=[60, 0], tag="Label_Outlet")
                                        dpg.bind_item_font("Label_Outlet", GUI_constants.FONT_BOLD)									
                                        posy = 50
                                        dpg.add_text('Measurement        Limits', pos=[15, 25])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_T3", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_T3", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[°C]', pos=[125, posy+5], tag="T3")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], callback= lambda: dpg.set_value("Flag_Outlet_Temperature_Upper_Limit", dpg.get_value("Flag_T3_Upper_Limit")), tag="Flag_T3_Upper_Limit")
                                        dpg.bind_item_theme("Flag_T3_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="T3_Upper_Limit", user_data="T3_Upper_Limit", callback= lambda: dpg.set_value("Outlet_Temperature_Upper_Limit", dpg.get_value("T3_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], callback= lambda: dpg.set_value("Flag_Outlet_Temperature_Lower_Limit", dpg.get_value("Flag_T3_Lower_Limit")), tag="Flag_T3_Lower_Limit")
                                        dpg.bind_item_theme("Flag_T3_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="T3_Lower_Limit", user_data="T3_Lower_Limit", callback= lambda: dpg.set_value("Outlet_Temperature_Lower_Limit", dpg.get_value("T3_Lower_Limit")))
                                        dpg.bind_item_font("Flag_T3_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("T3_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_T3_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("T3_Lower_Limit", GUI_constants.FONT_SMALL)

                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+40], width=100, height=40, tag="Btn_Monitoring_P2", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_P2", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[psi]', pos=[125, posy*2+45], tag="P2")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+85], callback= lambda: dpg.set_value("Flag_Outlet_Pressure_Upper_Limit", dpg.get_value("Flag_P2_Upper_Limit")), tag="Flag_P2_Upper_Limit")
                                        dpg.bind_item_theme("Flag_P2_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+85], width=100, tag="P2_Upper_Limit", user_data="P2_Upper_Limit", callback= lambda: dpg.set_value("Outlet_Pressure_Upper_Limit", dpg.get_value("P2_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+105], callback= lambda: dpg.set_value("Flag_Outlet_Pressure_Lower_Limit", dpg.get_value("Flag_P2_Lower_Limit")), tag="Flag_P2_Lower_Limit")
                                        dpg.bind_item_theme("Flag_P2_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+105], width=100, tag="P2_Lower_Limit", user_data="P2_Lower_Limit", callback= lambda: dpg.set_value("Outlet_Pressure_Lower_Limit", dpg.get_value("P2_Lower_Limit")))
                                        dpg.bind_item_font("Flag_P2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("P2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_P2_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("P2_Lower_Limit", GUI_constants.FONT_SMALL)	

                                    with dpg.child_window(pos=[670, 160], width=200, height=230, border=True, tag="Window_6_Manual_Control"):
                                        dpg.bind_item_theme("Window_6_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Particle Injection', pos=[35, 0], tag="Label_Particle_Injection")
                                        dpg.bind_item_font("Label_Particle_Injection", GUI_constants.FONT_BOLD)
                                        posy = 50
                                        dpg.add_text('Measurement        Limits', pos=[15, 25])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_Particle_Motor", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_Particle_Motor", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[steps]', pos=[125, posy+5], tag="Monitoring_Particle_Motor")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_Monitoring_Particle_Motor_Upper_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Particle_Motor_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', step=1, min_value=0, min_clamped=True, pos=[35, posy+45], width=100, tag="Monitoring_Particle_Motor_Upper_Limit", user_data="Monitoring_Particle_Motor_Upper_Limit")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_Monitoring_Particle_Motor_Lower_Limit")
                                        dpg.bind_item_theme("Flag_Monitoring_Particle_Motor_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', step=1, min_value=0, min_clamped=True, pos=[35, posy+65], width=100, tag="Monitoring_Particle_Motor_Lower_Limit", user_data="Monitoring_Particle_Motor_Lower_Limit")
                                        dpg.bind_item_font("Flag_Monitoring_Particle_Motor_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Particle_Motor_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_Monitoring_Particle_Motor_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Monitoring_Particle_Motor_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.add_drag_int(label="", pos=[10, posy+90], width=90, clamped=True, default_value=0, min_value=0, max_value=1000, speed=10, tag="Set_Monitoring_Particle_Motor_Value")
                                        dpg.bind_item_theme("Set_Monitoring_Particle_Motor_Value", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Monitoring_Particle_Motor_Value", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[100, posy+90], width=90, height=31, enabled=False, tag="Btn_Set_Monitoring_Particle_Motor_Value")#, callback=set_particle_injection_speed)
                                        dpg.bind_item_theme("Btn_Set_Monitoring_Particle_Motor_Value", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_button(label="ON", pos=[10, posy+135], width=180, height=35, enabled=False, tag="Btn_Toggle_Monitoring_Particle_Motor")#, callback=toggle_particle_injection)
                                        dpg.bind_item_theme("Btn_Toggle_Monitoring_Particle_Motor", GUI_constants.THEME_BTN_DISABLED_GREEN)												
                                        
                                    with dpg.child_window(pos=[670, 430], width=200, height=100, border=True, tag="Window_7_Manual_Control"):
                                        dpg.bind_item_theme("Window_7_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        posy = 10
                                        dpg.add_button(label="0", pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_Particle_Pump", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_Particle_Pump", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('Speed [%]', pos=[125, posy+5], tag="Monitoring_Particle_Pump")
                                        dpg.add_drag_int(label="", pos=[10, posy+45], width=90, clamped=True, default_value=0, min_value=0, max_value=100, speed=1, tag="Set_Monitoring_Particle_Pump_Value")
                                        dpg.bind_item_theme("Set_Monitoring_Particle_Pump_Value", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Monitoring_Particle_Pump_Value", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[100, posy+45], width=90, height=31, enabled=False, tag="Btn_Set_Monitoring_Particle_Pump_Value")#, callback=set_particle_pump_speed)
                                        dpg.bind_item_theme("Btn_Set_Monitoring_Particle_Pump_Value", GUI_constants.THEME_BTN_DISABLED_WHITE)

                                    with dpg.child_window(pos=[925, 160], width=180, height=240, border=True, tag="Window_8_Manual_Control"):
                                        dpg.bind_item_theme("Window_8_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Inlet', pos=[70, 0], tag="Label_Inlet")
                                        dpg.bind_item_font("Label_Inlet", GUI_constants.FONT_BOLD)
                                        posy = 50
                                        dpg.add_text('Measurement        Limits', pos=[15, 25])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_T2", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_T2", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[°C]', pos=[125, posy+5], tag="T2")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], callback= lambda: dpg.set_value("Flag_Inlet_Temperature_Upper_Limit", dpg.get_value("Flag_T2_Upper_Limit")), tag="Flag_T2_Upper_Limit")
                                        dpg.bind_item_theme("Flag_T2_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="T2_Upper_Limit", user_data="T2_Upper_Limit", callback= lambda: dpg.set_value("Inlet_Temperature_Upper_Limit", dpg.get_value("T2_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], callback= lambda: dpg.set_value("Flag_Inlet_Temperature_Lower_Limit", dpg.get_value("Flag_T2_Lower_Limit")), tag="Flag_T2_Lower_Limit")
                                        dpg.bind_item_theme("Flag_T2_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="T2_Lower_Limit", user_data="T2_Lower_Limit", callback= lambda: dpg.set_value("Inlet_Temperature_Lower_Limit", dpg.get_value("T2_Lower_Limit")))
                                        dpg.bind_item_font("Flag_T2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("T2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_T2_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("T2_Lower_Limit", GUI_constants.FONT_SMALL)

                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+40], width=100, height=40, tag="Btn_Monitoring_P1", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_P1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[psi]', pos=[125, posy*2+45], tag="P1")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+85], callback= lambda: dpg.set_value("Flag_Inlet_Pressure_Upper_Limit", dpg.get_value("Flag_P1_Upper_Limit")), tag="Flag_P1_Upper_Limit")
                                        dpg.bind_item_theme("Flag_P1_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+85], width=100, tag="P1_Upper_Limit", user_data="P1_Upper_Limit", callback= lambda: dpg.set_value("Inlet_Pressure_Upper_Limit", dpg.get_value("P1_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+105], callback= lambda: dpg.set_value("Flag_Inlet_Pressure_Lower_Limit", dpg.get_value("Flag_P1_Lower_Limit")), tag="Flag_P1_Lower_Limit")
                                        dpg.bind_item_theme("Flag_P1_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+105], width=100, tag="P1_Lower_Limit", user_data="P1_Lower_Limit", callback= lambda: dpg.set_value("Inlet_Pressure_Lower_Limit", dpg.get_value("P1_Lower_Limit")))
                                        dpg.bind_item_font("Flag_P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("P1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_P1_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("P1_Lower_Limit", GUI_constants.FONT_SMALL)

                                    with dpg.child_window(pos=[240, 30], width=180, height=110, border=True, tag="Window_9_Manual_Control"):
                                        dpg.bind_item_theme("Window_9_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Over-Flow Valve Open [%]', pos=[10, 0], tag="Monitoring_Over-Flow_Valve")
                                        dpg.add_drag_int(label="", pos=[10, 25], width=160, clamped=True, default_value=0, min_value=0, max_value=100, speed=1, tag="Set_Over-Flow_Valve")
                                        dpg.bind_item_theme("Set_Over-Flow_Valve", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Over-Flow_Valve", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[10, 60], width=80, height=40, enabled=False, tag="Btn_Set_Over-Flow_Valve")#, callback=set_over_flow_valve)
                                        dpg.bind_item_theme("Btn_Set_Over-Flow_Valve", GUI_constants.THEME_BTN_DISABLED_WHITE)												
                                        dpg.add_button(label="OPEN", pos=[90, 60], width=80, height=40, enabled=False, tag="Btn_Over-Flow_Valve_Open")#, callback=set_over_flow_valve_open)
                                        dpg.bind_item_theme("Btn_Over-Flow_Valve_Open", GUI_constants.THEME_BTN_DISABLED_RED)

                                    with dpg.child_window(pos=[240, 240], width=180, height=110, border=True, tag="Window_10_Manual_Control"):
                                        dpg.bind_item_theme("Window_10_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Under-Flow Valve Open [%]', pos=[5, 0], tag="Monitoring_Under-Flow_Valve")
                                        dpg.add_drag_int(label="", pos=[10, 25], width=160, clamped=True, default_value=100, min_value=0, max_value=100, speed=1, tag="Set_Under-Flow_Valve")
                                        dpg.bind_item_theme("Set_Under-Flow_Valve", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Under-Flow_Valve", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[10, 60], width=80, height=40, enabled=False, tag="Btn_Set_Under-Flow_Valve")#, callback=set_under_flow_valve)
                                        dpg.bind_item_theme("Btn_Set_Under-Flow_Valve", GUI_constants.THEME_BTN_DISABLED_WHITE)												
                                        dpg.add_button(label="OPEN", pos=[90, 60], width=80, height=40, enabled=False, tag="Btn_Under-Flow_Valve_Open")#, callback=set_under_flow_valve_open)
                                        dpg.bind_item_theme("Btn_Under-Flow_Valve_Open", GUI_constants.THEME_BTN_DISABLED_RED)

                                    with dpg.child_window(pos=[360, 440], width=180, height=110, border=True, tag="Window_11_Manual_Control"):
                                        dpg.bind_item_theme("Window_11_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Bypass Valve Open [%]', pos=[10, 0], tag="Monitoring_Bypass_Valve")
                                        dpg.add_drag_int(label="", pos=[10, 25], width=160, clamped=True, default_value=0, min_value=0, max_value=100, speed=1, tag="Set_Bypass_Valve")
                                        dpg.bind_item_theme("Set_Bypass_Valve", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_Bypass_Valve", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[10, 60], width=80, height=40, enabled=False, tag="Btn_Set_Bypass_Valve")#, callback=set_bypass_valve)
                                        dpg.bind_item_theme("Btn_Set_Bypass_Valve", GUI_constants.THEME_BTN_DISABLED_WHITE)												
                                        dpg.add_button(label="OPEN", pos=[90, 60], width=80, height=40, enabled=False, tag="Btn_Bypass_Valve_Open")#, callback=set_bypass_valve_open)
                                        dpg.bind_item_theme("Btn_Bypass_Valve_Open", GUI_constants.THEME_BTN_DISABLED_RED)

                                    with dpg.child_window(pos=[670, 650], width=200, height=240, border=True, tag="Window_12_Manual_Control"):
                                        dpg.bind_item_theme("Window_12_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Oil Flow Meter', pos=[40, 0], tag="Label_Oil_Flow_Mass")
                                        dpg.bind_item_font("Label_Oil_Flow_Mass", GUI_constants.FONT_BOLD)
                                        posy = 50
                                        dpg.add_text('Measurement        Limits', pos=[15, 25])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_TF1", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_TF1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[°C]', pos=[125, posy+5], tag="TF1")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_TF1_Upper_Limit")
                                        dpg.bind_item_theme("Flag_TF1_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="TF1_Upper_Limit", user_data="TF1_Upper_Limit")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_TF1_Lower_Limit")
                                        dpg.bind_item_theme("Flag_TF1_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="TF1_Lower_Limit", user_data="TF1_Lower_Limit")
                                        dpg.bind_item_font("Flag_TF1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("TF1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_TF1_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("TF1_Lower_Limit", GUI_constants.FONT_SMALL)

                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+40], width=100, height=40, tag="Btn_Monitoring_F1", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_F1", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[L/h]', pos=[125, posy*2+45], tag="F1")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+85], callback= lambda: dpg.set_value("Flag_Oil_Flow_Mass_Upper_Limit", dpg.get_value("Flag_F1_Upper_Limit")), tag="Flag_F1_Upper_Limit")
                                        dpg.bind_item_theme("Flag_F1_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+85], width=100, tag="F1_Upper_Limit", user_data="F1_Upper_Limit", callback= lambda: dpg.set_value("Oil_Flow_Mass_Upper_Limit", dpg.get_value("F1_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+105], callback= lambda: dpg.set_value("Flag_Oil_Flow_Mass_Lower_Limit", dpg.get_value("Flag_F1_Lower_Limit")), tag="Flag_F1_Lower_Limit")
                                        dpg.bind_item_theme("Flag_F1_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+105], width=100, tag="F1_Lower_Limit", user_data="F1_Lower_Limit", callback= lambda: dpg.set_value("Oil_Flow_Mass_Lower_Limit", dpg.get_value("F1_Lower_Limit")))
                                        dpg.bind_item_font("Flag_F1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("F1_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_F1_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("F1_Lower_Limit", GUI_constants.FONT_SMALL)

                                    with dpg.child_window(pos=[905, 620], width=200, height=270, border=True, tag="Window_13_Manual_Control"):
                                        dpg.bind_item_theme("Window_13_Manual_Control", GUI_constants.THEME_BACKGROUND_WHITE)
                                        dpg.add_text('Air Flow Meter', pos=[40, 0], tag="Label_Air_Flow_Mass")
                                        dpg.bind_item_font("Label_Air_Flow_Mass", GUI_constants.FONT_BOLD)		
                                        posy = 50
                                        dpg.add_text('Measurement        Limits', pos=[15, 25])
                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy], width=100, height=40, tag="Btn_Monitoring_TF2", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_TF2", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[°C]', pos=[125, posy+5], tag="TF2")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+45], tag="Flag_TF2_Upper_Limit")
                                        dpg.bind_item_theme("Flag_TF2_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+45], width=100, tag="TF2_Upper_Limit", user_data="TF2_Upper_Limit")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy+65], tag="Flag_TF2_Lower_Limit")
                                        dpg.bind_item_theme("Flag_TF2_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy+65], width=100, tag="TF2_Lower_Limit", user_data="TF2_Lower_Limit")
                                        dpg.bind_item_font("Flag_TF2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("TF2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_TF2_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("TF2_Lower_Limit", GUI_constants.FONT_SMALL)

                                        dpg.add_button(label=dpg.get_value("99"), pos=[10, posy*2+40], width=100, height=40, tag="Btn_Monitoring_F2", enabled=False)
                                        dpg.bind_item_theme("Btn_Monitoring_F2", GUI_constants.THEME_BTN_DISABLED_WHITE)
                                        dpg.add_text('[NL/s]', pos=[125, posy*2+45], tag="F2")
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+85], callback= lambda: dpg.set_value("Flag_Air_Flow_Mass_Upper_Limit", dpg.get_value("Flag_F2_Upper_Limit")), tag="Flag_F2_Upper_Limit")
                                        dpg.bind_item_theme("Flag_F2_Upper_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Upper", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+85], width=100, tag="F2_Upper_Limit", user_data="F2_Upper_Limit", callback= lambda: dpg.set_value("Air_Flow_Mass_Upper_Limit", dpg.get_value("F2_Upper_Limit")))
                                        dpg.add_checkbox(default_value=False, pos=[10, posy*2+105], callback= lambda: dpg.set_value("Flag_Air_Flow_Mass_Lower_Limit", dpg.get_value("Flag_F2_Lower_Limit")), tag="Flag_F2_Lower_Limit")
                                        dpg.bind_item_theme("Flag_F2_Lower_Limit", GUI_constants.THEME_BORDER)
                                        dpg.add_input_float(label="Lower", format='%.0f', min_value=0, min_clamped=True, step=10, pos=[35, posy*2+105], width=100, tag="F2_Lower_Limit", user_data="F2_Lower_Limit", callback= lambda: dpg.set_value("Air_Flow_Mass_Lower_Limit", dpg.get_value("F2_Lower_Limit")))
                                        dpg.bind_item_font("Flag_F2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("F2_Upper_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("Flag_F2_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.bind_item_font("F2_Lower_Limit", GUI_constants.FONT_SMALL)
                                        dpg.add_drag_float(label="", pos=[10, posy+180], width=90, format='%.3f', min_value=0.0, clamped=True, max_value=23.597, speed=1, tag="Set_F2_Value")
                                        dpg.bind_item_theme("Set_F2_Value", GUI_constants.THEME_BORDER)
                                        dpg.bind_item_font("Set_F2_Value", GUI_constants.FONT_MEDIUM)
                                        dpg.add_button(label="SET", pos=[100, posy+180], width=90, height=31, tag="Btn_Set_F2_Value", enabled=False)#, callback=set_air_flow)
                                        dpg.bind_item_theme("Btn_Set_F2_Value", GUI_constants.THEME_BTN_DISABLED_WHITE)														
                                        
                with dpg.tab(label=" MetalSCAN ", tag="Tab_MetalSCAN"):

                    dpg.add_text('MetalSCAN Measurements', pos=[10, 40], tag="MetalSCAN_Measurements")
                    dpg.bind_item_font("MetalSCAN_Measurements", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10,80], autosize_x=True, autosize_y=True, border=False, tag="Window_1_MetalSCAN"):
                        dpg.add_separator()
                        with dpg.child_window(pos=[10,10], autosize_x=True, autosize_y=True, border=False):
                            with dpg.tab_bar(label="MetalSCAN_W1", reorderable=False, tag='MetalSCAN_W1'):
                                with dpg.tab(label=' MetalSCAN 1 (Test 1/4") ', tag="MetalSCAN_1_Tab"):
                                    dpg.add_text('Status', pos=[10, 30])
                                    with dpg.child_window(pos=[10,60], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Status", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_1_Satus"):
                                            """
                                            d = METALSCAN_GENERAL_COLUMNS
                                            dpg.add_table_column(label=list(d.items())[0][0], tag="MetalSCAN_1_Satus_Quantity")	
                                            dpg.add_table_column(label=list(d.items())[1][0], tag="MetalSCAN_1_Satus_Value")
                                            d = METALSCAN_GENERAL_ORDER
                                            for i in range(0, 20):
                                                with dpg.table_row():
                                                    dpg.add_text(list(d.items())[i][0])
                                                    with dpg.table_cell():
                                                        with dpg.child_window(height=25, border=False):
                                                            dpg.add_text("val", tag="MS_1_"+list(d.items())[i][0])
                                                            dpg.set_value("MS_1_"+list(d.items())[i][0], "MS_1_"+list(d.items())[i][0])
                                                            MS1_Satus_Value[list(d.items())[i][0]] = "MS_1_"+list(d.items())[i][0]
                                            """
                                        dpg.add_button(label="Clear Counts", pos=[10, 270], width=190, height=30, tag="Btn_MetalSCAN_1_Clear_Counts")#, callback=clear_metalscan_1)
                                        dpg.bind_item_theme("Btn_MetalSCAN_1_Clear_Counts", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        dpg.add_button(label="Get Noise Trace", pos=[210, 270], width=190, height=30, tag="Btn_MetalSCAN_1_Get_Noise_Trace")#, callback=get_noise_trace_metalscan_1)
                                        dpg.bind_item_theme("Btn_MetalSCAN_1_Get_Noise_Trace", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        d = ['Last Trace', 'Accepted Trace', 'Rejected Trace']
                                        dpg.add_combo(d, default_value=d[0], pos=[410, 273], width=190, tag="Select_MetalSCAN_1_Trace")#, callback=set_metalscan_1_trace_type)

                                    dpg.add_text('Ferrous Bins', pos=[10, 365])
                                    with dpg.child_window(pos=[10,395], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_1_Ferrous_Bins"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_1"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_1"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_1"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS1_Ferrous_Bins_Value[str(i)+str(j)] = "MS_1"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0]
                                            """
                                    dpg.add_text('Non-Ferrous Bins', pos=[10, 660])
                                    with dpg.child_window(pos=[10,690], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Non-Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_1_Non-Ferrous_Bins"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")

                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_1"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_1"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_1"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS1_Non_Ferrous_Bins_Value[str(i)+str(j)] = "MS_1"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0]
                                            """
                                    dpg.add_text('Trace Display', pos=[620, 30])
                                    with dpg.child_window(pos=[620, 60], width=-1, height=450, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.plot(crosshairs=True, width=-1, height=-1, tag="Plot_Trace_MetalSCAN_1") as plot_12:
                                            #optionally create legend
                                            dpg.add_plot_legend(horizontal=False, location=5)

                                            #REQUIRED: create x and y axes
                                            dpg.add_plot_axis(dpg.mvXAxis, label="Time [ms]", tag="plot_12_x_axis")
                                            dpg.add_plot_axis(dpg.mvYAxis, label="Voltage [uV]", tag="plot_12_y_axis")
                                            dpg.set_axis_limits("plot_12_x_axis", 0, 700000)
                                            dpg.set_axis_limits("plot_12_y_axis", -500, 500)
                                            
                                            #series belong to a y axis
                                            dpg.add_line_series(Empty_array, Empty_array, label='I-Channel', parent="plot_12_y_axis", tag="MetalSCAN_1_I-Channel_Series")
                                            dpg.add_line_series(Empty_array, Empty_array, label='Q-Channel', parent="plot_12_y_axis", tag="MetalSCAN_1_Q-Channel_Series")
                                    dpg.bind_item_theme(plot_12, GUI_constants.THEME_PLOT)

                                    dpg.add_text('Trace Information', pos=[620, 510])
                                    with dpg.child_window(pos=[620,540], width=-1, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Trace Information", width=-1, height=400, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_1_Trace_Information"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_TRACE_COLUMNS
                                            for i in range(0, 3):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            d = METALSCAN_TRACE_UNITS
                                            for i in range(0, 18):
                                                with dpg.table_row():
                                                    for j in range(0, 3):
                                                        if j == 0: dpg.add_text(list(d.items())[i][0])
                                                        if j == 2: dpg.add_text(list(d.items())[i][1])
                                                        if j == 1:	
                                                            with dpg.table_cell():
                                                                with dpg.child_window(height=25, border=False):
                                                                    dpg.add_text("val", tag="MS_1"+"_Trace Inf_"+str(i))
                                                                    dpg.set_value("MS_1"+"_Trace Inf_"+str(i), "MS_1"+"_Trace Inf_"+str(i))
                                                                    MS1_Trace_Inf_Value[str(i)+str(j)] = "MS_1"+"_Trace Inf_"+str(i)
                                            """

                                with dpg.tab(label=' MetalSCAN 2 (Test 3/4") ', tag="MetalSCAN_2_Tab"):
                                    dpg.add_text('Status', pos=[10, 30])
                                    with dpg.child_window(pos=[10,60], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Status", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_2_Satus"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_GENERAL_COLUMNS
                                            dpg.add_table_column(label=list(d.items())[0][0], tag="MetalSCAN_2_Satus_Quantity")	
                                            dpg.add_table_column(label=list(d.items())[1][0], tag="MetalSCAN_2_Satus_Value")
                                            d = METALSCAN_GENERAL_ORDER
                                            for i in range(0, 20):
                                                with dpg.table_row():
                                                    dpg.add_text(list(d.items())[i][0])
                                                    with dpg.table_cell():
                                                        with dpg.child_window(height=25, border=False):
                                                            dpg.add_text("val", tag="MS_2_"+list(d.items())[i][0])
                                                            dpg.set_value("MS_2_"+list(d.items())[i][0], "MS_2_"+list(d.items())[i][0])
                                                            MS2_Satus_Value[list(d.items())[i][0]] = "MS_2_"+list(d.items())[i][0]
                                            """

                                        dpg.add_button(label="Clear Counts", pos=[10, 270], width=190, height=30, tag="Btn_MetalSCAN_2_Clear_Counts")#, callback=clear_metalscan_2)
                                        dpg.bind_item_theme("Btn_MetalSCAN_2_Clear_Counts", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        dpg.add_button(label="Get Noise Trace", pos=[210, 270], width=190, height=30, tag="Btn_MetalSCAN_2_Get_Noise_Trace")#, callback=get_noise_trace_metalscan_2)
                                        dpg.bind_item_theme("Btn_MetalSCAN_2_Get_Noise_Trace", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        d = ['Last Trace', 'Accepted Trace', 'Rejected Trace']
                                        dpg.add_combo(d, default_value=d[0], pos=[410, 273], width=190, tag="Select_MetalSCAN_2_Trace")#, callback=set_metalscan_2_trace_type)

                                    dpg.add_text('Ferrous Bins', pos=[10, 365])
                                    with dpg.child_window(pos=[10,395], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_2_Ferrous_Bins"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_2"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_2"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_2"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS2_Ferrous_Bins_Value[str(i)+str(j)] = "MS_2"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0]													
                                            """

                                    dpg.add_text('Non-Ferrous Bins', pos=[10, 660])
                                    with dpg.child_window(pos=[10,690], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Non-Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_2_Non-Ferrous_Bins"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_2"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_2"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_2"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS2_Non_Ferrous_Bins_Value[str(i)+str(j)] = "MS_2"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0]														
                                            """

                                    dpg.add_text('Trace Display', pos=[620, 30])
                                    with dpg.child_window(pos=[620, 60], width=-1, height=450, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.plot(crosshairs=True, width=-1, height=-1, tag="Plot_Trace_MetalSCAN_2") as plot_13:
                                            #optionally create legend
                                            dpg.add_plot_legend(horizontal=False, location=5)

                                            #REQUIRED: create x and y axes
                                            dpg.add_plot_axis(dpg.mvXAxis, label="Time [ms]", tag="plot_13_x_axis")
                                            dpg.add_plot_axis(dpg.mvYAxis, label="Voltage [uV]", tag="plot_13_y_axis")
                                            dpg.set_axis_limits("plot_13_x_axis", 0, 700000)
                                            dpg.set_axis_limits("plot_13_y_axis", -500, 500)
                                            
                                            #series belong to a y axis
                                            dpg.add_line_series(Empty_array, Empty_array, label='I-Channel', parent="plot_13_y_axis", tag="MetalSCAN_2_I-Channel_Series")
                                            dpg.add_line_series(Empty_array, Empty_array, label='Q-Channel', parent="plot_13_y_axis", tag="MetalSCAN_2_Q-Channel_Series")
                                    dpg.bind_item_theme(plot_13, GUI_constants.THEME_PLOT)

                                    dpg.add_text('Trace Information', pos=[620, 510])
                                    with dpg.child_window(pos=[620,540], width=-1, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Trace Information", width=-1, height=400, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_2_Trace_Information"):
                                            
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_TRACE_COLUMNS;
                                            for i in range(0, 3):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            d = METALSCAN_TRACE_UNITS;
                                            for i in range(0, 18):
                                                with dpg.table_row():
                                                    for j in range(0, 3):
                                                        if j == 0: dpg.add_text(list(d.items())[i][0])
                                                        if j == 2: dpg.add_text(list(d.items())[i][1])
                                                        if j == 1:	
                                                            with dpg.table_cell():
                                                                with dpg.child_window(height=25, border=False):
                                                                    dpg.add_text("val", tag="MS_2"+"_Trace Inf_"+str(i))
                                                                    dpg.set_value("MS_2"+"_Trace Inf_"+str(i), "MS_2"+"_Trace Inf_"+str(i))
                                                                    MS2_Trace_Inf_Value[str(i)+str(j)] = "MS_2"+"_Trace Inf_"+str(i)
                                            """

                                with dpg.tab(label=' MetalSCAN 3 (Support 3/8") ', tag="MetalSCAN_3_Tab", show=True):
                                    dpg.add_text('Status', pos=[10, 30])
                                    with dpg.child_window(pos=[10,60], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Status", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_3_Satus"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            
                                            """
                                            d = METALSCAN_GENERAL_COLUMNS
                                            dpg.add_table_column(label=list(d.items())[0][0], tag="MetalSCAN_3_Satus_Quantity")	
                                            dpg.add_table_column(label=list(d.items())[1][0], tag="MetalSCAN_3_Satus_Value")
                                            d = METALSCAN_GENERAL_ORDER
                                            for i in range(0, 20):
                                                with dpg.table_row():
                                                    dpg.add_text(list(d.items())[i][0])
                                                    with dpg.table_cell():
                                                        with dpg.child_window(height=25, border=False):
                                                            dpg.add_text("val", tag="MS_3_"+list(d.items())[i][0])
                                                            dpg.set_value("MS_3_"+list(d.items())[i][0], "MS_3_"+list(d.items())[i][0])
                                                            MS3_Satus_Value[list(d.items())[i][0]] = "MS_3_"+list(d.items())[i][0]
                                            """
                                        dpg.add_button(label="Clear Counts", pos=[10, 270], width=190, height=30, tag="Btn_MetalSCAN_3_Clear_Counts")#, callback=clear_metalscan_3)
                                        dpg.bind_item_theme("Btn_MetalSCAN_3_Clear_Counts", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        dpg.add_button(label="Get Noise Trace", pos=[210, 270], width=190, height=30, tag="Btn_MetalSCAN_3_Get_Noise_Trace")#, callback=get_noise_trace_metalscan_3)
                                        dpg.bind_item_theme("Btn_MetalSCAN_3_Get_Noise_Trace", GUI_constants.THEME_BTN_ENABLED_WHITE)
                                        d = ['Last Trace', 'Accepted Trace', 'Rejected Trace']
                                        dpg.add_combo(d, default_value=d[0], pos=[410, 273], width=190, tag="Select_MetalSCAN_3_Trace")#, callback=set_metalscan_3_trace_type)

                                    dpg.add_text('Ferrous Bins', pos=[10, 365])
                                    with dpg.child_window(pos=[10,395], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_3_Ferrous_Bins"):
                                            
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")

                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_3"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_3"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_3"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS3_Ferrous_Bins_Value[str(i)+str(j)] = "MS_3"+"_Ferrous Bins_"+str(i)+list(d.items())[j+1][0]
                                            """

                                    dpg.add_text('Non-Ferrous Bins', pos=[10, 660])
                                    with dpg.child_window(pos=[10,690], width=600, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Non-Ferrous Bins", width=-1, height=250, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_3_Non-Ferrous_Bins"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                            """
                                            d = METALSCAN_BINS_COLUMNS
                                            for i in range(0, 6):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(i)
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("val", tag="MS_3"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                dpg.set_value("MS_3"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0], "MS_3"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0])
                                                                MS3_Non_Ferrous_Bins_Value[str(i)+str(j)] = "MS_3"+"_Non-Ferrous Bins_"+str(i)+list(d.items())[j+1][0]
                                            """
                                    dpg.add_text('Trace Display', pos=[620, 30])
                                    with dpg.child_window(pos=[620, 60], width=-1, height=450, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.plot(crosshairs=True, width=-1, height=-1, tag="Plot_Trace_MetalSCAN_3") as plot_15:
                                            #optionally create legend
                                            dpg.add_plot_legend(horizontal=False, location=5)

                                            #REQUIRED: create x and y axes
                                            dpg.add_plot_axis(dpg.mvXAxis, label="Time [ms]", tag="plot_15_x_axis")
                                            dpg.add_plot_axis(dpg.mvYAxis, label="Voltage [uV]", tag="plot_15_y_axis")
                                            dpg.set_axis_limits("plot_15_x_axis", 0, 700000)
                                            dpg.set_axis_limits("plot_15_y_axis", -500, 500)
                                            
                                            #series belong to a y axis
                                            dpg.add_line_series(Empty_array, Empty_array, label='I-Channel', parent="plot_15_y_axis", tag="MetalSCAN_3_I-Channel_Series")
                                            dpg.add_line_series(Empty_array, Empty_array, label='Q-Channel', parent="plot_15_y_axis", tag="MetalSCAN_3_Q-Channel_Series")
                                    dpg.bind_item_theme(plot_15, GUI_constants.THEME_PLOT)

                                    dpg.add_text('Trace Information', pos=[620, 510])
                                    with dpg.child_window(pos=[620,540], width=-1, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_spacer()
                                        with dpg.table(label="Trace Information", width=-1, height=400, borders_outerH=True, borders_outerV=True, row_background=True, freeze_rows=1, sortable=True, resizable=True, scrollX=True, scrollY=True, tag="MetalSCAN_3_Trace_Information"):
                                            dpg.add_table_column(label='test')
                                            for i in range(0, 16):
                                                with dpg.table_row():
                                                    dpg.add_text(str(i))
                                                    for j in range(0, 5):
                                                        with dpg.table_cell():
                                                            with dpg.child_window(height=25, border=False):
                                                                dpg.add_text("value")
                                                                
                                            """
                                            d = METALSCAN_TRACE_COLUMNS
                                            for i in range(0, 3):
                                                dpg.add_table_column(label=list(d.items())[i][0])
                                            d = METALSCAN_TRACE_UNITS
                                            for i in range(0, 18):
                                                with dpg.table_row():
                                                    for j in range(0, 3):
                                                        if j == 0: dpg.add_text(list(d.items())[i][0])
                                                        if j == 2: dpg.add_text(list(d.items())[i][1])
                                                        if j == 1:	
                                                            with dpg.table_cell():
                                                                with dpg.child_window(height=25, border=False):
                                                                    dpg.add_text("val", tag="MS_3"+"_Trace Inf_"+str(i))
                                                                    dpg.set_value("MS_3"+"_Trace Inf_"+str(i), "MS_3"+"_Trace Inf_"+str(i))
                                                                    MS3_Trace_Inf_Value[str(i)+str(j)] = "MS_3"+"_Trace Inf_"+str(i)
                                            """
                                with dpg.tab(label=' Historic ', tag="MetalSCAN_Historic_Tab"):
                                    dpg.add_text('Historic Trace Display', pos=[10, 30])
                                    with dpg.child_window(pos=[10,60], width=500, autosize_y=True, border=False):
                                        dpg.add_separator()
                                        dpg.add_text('MetalSCAN Sensor', pos=[10, 10])
                                        d = ['MetalSCAN 1 (Scavenge 3/4")', 'MetalSCAN 2 (Test 1/4")', 'MetalSCAN 3 (Support 3/8")']
                                        dpg.add_combo(d, default_value=d[0], pos=[240, 10], width=250, tag="Select_MetalSCAN_Historic")
                                        dpg.add_text('Trace Select', pos=[10, 40])
                                        d = ['Last 100 Traces', 'Last 10 Traces', 'Largest Trace', 'Smallest Trace', 'Average Trace']
                                        dpg.add_combo(d, default_value=d[0], pos=[240, 40], width=250, tag="Select_MetalSCAN_Historic_Traces")

                with dpg.tab(label=" Communication ", tag="Tab_Communication"):

                    dpg.add_text('Data Acquisition', pos=[10, 40], tag="Data_Acquisition")
                    dpg.bind_item_font("Data_Acquisition", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 80], width=500, height=80, border=False, tag="Window_1_Communication"):
                        dpg.add_separator()
                        dpg.add_text('Heartbeat', pos=[10, 20])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 20], width=300, height=30, tag="Btn_Heartbeat", enabled=False)
                        dpg.bind_item_theme("Btn_Heartbeat", GUI_constants.THEME_BTN_DISABLED_WHITE)
                    
                    dpg.add_text('MetalSCAN Communication', pos=[10, 150], tag="MetalSCAN_Communication")
                    dpg.bind_item_font("MetalSCAN_Communication", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 190], width=500, height=100, border=False, tag="Window_2_Communication"):
                        dpg.add_separator()
                        dpg.add_button(label='Enable MetalSCAN Communication', pos=[200, 20], width=300, height=30, tag="Btn_Enable_MetalSCAN_Communication")#, callback=toggle_metalscan_communication)
                        dpg.bind_item_theme("Btn_Enable_MetalSCAN_Communication", GUI_constants.THEME_BTN_ENABLED_WHITE)
                        dpg.add_text('Packet Faults', pos=[10, 60])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 60], width=300, height=30, tag="Btn_MetalSCAN_Packet_Faults", enabled=False)
                        dpg.bind_item_theme("Btn_MetalSCAN_Packet_Faults", GUI_constants.THEME_BTN_DISABLED_WHITE)				

                    dpg.add_text('Motor Communication', pos=[10, 300], tag="Motor_Communication")
                    dpg.bind_item_font("Motor_Communication", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 340], width=500, height=300, border=False, tag="Window_3_Communication"):
                        dpg.add_separator()
                        dpg.add_text('Drive Status', pos=[10, 20])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 20], width=300, height=30, tag="Btn_Drive_Status", enabled=False)
                        dpg.bind_item_theme("Btn_Drive_Status", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_text('Drive Temperature [°C]', pos=[10, 60])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 60], width=300, height=30, tag="Btn_Drive_Temperature", enabled=False)
                        dpg.bind_item_theme("Btn_Drive_Temperature", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_text('BTRC Velocity Limit [rpm]', pos=[10, 100])
                        dpg.add_drag_int(pos=[200, 100], min_value=0, max_value=7500, speed=1, tag="BTRC_Velocity_Limit")
                        dpg.add_text('Drive Velocity Limit [rpm]', pos=[10, 140])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 140], width=300, height=30, tag="Btn_Drive_Velocity_Limit", enabled=False)
                        dpg.bind_item_theme("Btn_Drive_Velocity_Limit", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_button(label='Set Motor Operation Mode', pos=[200, 180], width=300, height=30, tag="Btn_Set_Motor_Operation_Mode")
                        dpg.bind_item_theme("Btn_Set_Motor_Operation_Mode", GUI_constants.THEME_BTN_ENABLED_WHITE)
                        dpg.add_button(label='Enable Soft Motor Power', pos=[200, 220], width=300, height=30, tag="Btn_Enable_Soft_Motor_Power")
                        dpg.bind_item_theme("Btn_Enable_Soft_Motor_Power", GUI_constants.THEME_BTN_ENABLED_WHITE)

                    dpg.add_text('Reserach Database', pos=[10, 610], tag="Reserach_Database")
                    dpg.bind_item_font("Reserach_Database", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 650], width=500, height=150, border=False, tag="Window_4_Communication"):
                        dpg.add_separator()
                        dpg.add_button(label='Read Database Fields', pos=[200, 20], width=300, height=30, tag="Btn_Read_Database_Fields")
                        dpg.bind_item_theme("Btn_Read_Database_Fields", GUI_constants.THEME_BTN_ENABLED_WHITE)
                        dpg.add_text('Read Token', pos=[10, 60])
                        dpg.add_button(label="TBD", pos=[200, 60], width=300, height=30, tag="Btn_Read_Token", enabled=False)
                        dpg.bind_item_theme("Btn_Read_Token", GUI_constants.THEME_BTN_DISABLED_WHITE)
                        dpg.add_text('Write Token', pos=[10, 100])
                        dpg.add_button(label="TBD", pos=[200, 100], width=300, height=30, tag="Btn_Write_Token", enabled=False)
                        dpg.bind_item_theme("Btn_Write_Token", GUI_constants.THEME_BTN_DISABLED_WHITE)
                    
                    dpg.add_text('Socket Server Clients', pos=[10, 810], tag="Socket_Server_Clients")
                    dpg.bind_item_font("Socket_Server_Clients", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 850], width=500, height=250, border=False, tag="Window_5_Communication"):
                        dpg.add_separator()
                        dpg.add_listbox(pos=[10, 20], width=480, num_items=5, tag="List_Socket_Server_Clients")
                        dpg.bind_item_theme("List_Socket_Server_Clients", GUI_constants.THEME_BORDER)

                    dpg.add_text('Flow Meter Conditioner', pos=[520, 40], tag="Flow_Meter_Conditioner")
                    dpg.bind_item_font("Flow_Meter_Conditioner", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[520, 80], width=500, height=200, border=False, tag="Window_6_Communication"):
                        dpg.add_separator()
                        dpg.add_button(label='Enable Flow Meter Communication', pos=[200, 20], width=300, height=30, tag="Btn_Enable_Flow_Meter_Communication")
                        dpg.bind_item_theme("Btn_Enable_Flow_Meter_Communication", GUI_constants.THEME_BTN_ENABLED_WHITE)					
                        dpg.add_text('Measurement Interval [s]', pos=[10, 60])
                        dpg.add_drag_int(pos=[200, 60], min_value=0, max_value=1000, speed=1, tag="Flow_Meter_Measurement_Interval")
                        dpg.add_text('Test Pulse Out Interval [s]', pos=[10, 100])
                        dpg.add_drag_int(pos=[200, 100], min_value=0, max_value=1000, speed=1, tag="Flow_Meter_Test_Pulse_Out_Interval")
                        dpg.add_button(label='Set Flow Meter Settings', pos=[200, 140], width=300, height=30, tag="Btn_Set_Flow_Meter_Settings")
                        dpg.bind_item_theme("Btn_Set_Flow_Meter_Settings", GUI_constants.THEME_BTN_ENABLED_WHITE)																				

                    dpg.add_text('External Notification Clients and Control Fobs', pos=[520, 260], tag="External_Notification_Clients")
                    dpg.bind_item_font("External_Notification_Clients", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[520, 300], width=500, height=250, border=False, tag="Window_7_Communication"):
                        dpg.add_separator()
                        dpg.add_listbox(pos=[10, 20], width=480, num_items=5, tag="List_External_Notification_Clients")
                        dpg.bind_item_theme("List_External_Notification_Clients", GUI_constants.THEME_BORDER)

                    dpg.add_text('Front Panel Communication', pos=[520, 450], tag="Front_Panel_Communication")
                    dpg.bind_item_font("Front_Panel_Communication", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[520, 490], width=500, height=100, border=False, tag="Window_8_Communication"):
                        dpg.add_separator()
                        dpg.add_button(label='Enable Front Panel Communication', pos=[200, 20], width=300, height=30, tag="Btn_Enable_Front_Panel_Communication")
                        dpg.bind_item_theme("Btn_Enable_Front_Panel_Communication", GUI_constants.THEME_BTN_ENABLED_WHITE)
                        dpg.add_text('Packet Faults', pos=[10, 60])
                        dpg.add_button(label=dpg.get_value("99"), pos=[200, 60], width=300, height=30, tag="Btn_Front_Panel_Packet_Faults", enabled=False)
                        dpg.bind_item_theme("Btn_Front_Panel_Packet_Faults", GUI_constants.THEME_BTN_DISABLED_WHITE)	

                with dpg.tab(label=" Room Control ", tag="Tab_Room_Control", show=False):

                    dpg.add_text('System Overview', pos=[20, 40], tag="System_Overview")
                    dpg.bind_item_font("System_Overview", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 80], width=800, height=50, border=False, tag="Window_1_Room_Control"):
                        dpg.add_separator()

                    dpg.add_text('Demonstation Controls', pos=[20, 130], tag="Demonstation_Controls")
                    dpg.bind_item_font("Demonstation_Controls", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 170], width=800, height=50, border=False, tag="Window_2_Room_Control"):
                        dpg.add_separator()

                    dpg.add_text('Lighting', pos=[920, 40], tag="Lighting")
                    dpg.bind_item_font("Lighting", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[910, 80], width=-1, height=150, border=False, tag="Window_3_Room_Control"):
                        dpg.add_separator()
                        dpg.add_text('LED Strip #1', pos=[20, 10])
                        d = ['Off', 'Breathe']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 10], width=190, tag="Select_LED_Strip_1")
                        dpg.add_text('LED Strip #2', pos=[20, 40])
                        d = ['Off', 'Breathe']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 40], width=190, tag="Select_LED_Strip_2")
                        dpg.add_text('LED Strip #3', pos=[20, 70])
                        d = ['Off', 'Breathe']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 70], width=190, tag="Select_LED_Strip_3")

                    dpg.add_text('Air Conditioning', pos=[920, 180], tag="Air_Conditioning")
                    dpg.bind_item_font("Air_Conditioning", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[910, 220], width=-1, height=300, border=False, tag="Window_4_Room_Control"):
                        dpg.add_separator()
                        dpg.add_text('Power Status', pos=[20, 10])
                        d = ['On', 'Off']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 10], width=190, tag="Select_Power_Status_Air_Conditioning")
                        dpg.add_text('Fan Status', pos=[20, 40])
                        d = ['Auto', 'Low', 'Mwedium', 'High']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 40], width=190, tag="Select_Fan_Status_Air_Conditioning")
                        dpg.add_text('Desired Temperature [°C]', pos=[20, 70])
                        dpg.add_drag_int(pos=[200, 70], width=190, min_value=0, max_value=45, speed=1, default_value=17, tag="Set_Desired_Temperature_Air_Conditioning")
                        dpg.add_text('LED Satus', pos=[20, 100])
                        d = ['On', 'Off']
                        dpg.add_combo(d, default_value=d[0], pos=[200, 100], width=190, tag="Select_LED_Satus_Air_Conditioning")

                with dpg.tab(label=" Calibration ", tag="Tab_Calibration"):

                    dpg.add_text('Radial Loading PID Gains', pos=[20, 40], tag="Radial_Loading_PID_Gains")
                    dpg.bind_item_font("Radial_Loading_PID_Gains", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 80], width=600, height=400, border=False, tag="Window_1_Calibration"):
                        dpg.add_separator()
                        dpg.add_text('Proportional Gain', pos=[20, 10])
                        dpg.add_input_text(pos=[250, 10], width=300, tag='Radial_Proportional_Gain_Value')
                        dpg.add_text('Integral Gain', pos=[20, 50])
                        dpg.add_input_text(pos=[250, 50], width=300, tag='Radial_Integral_Gain_Value')
                        dpg.add_text('Derivative Gain', pos=[20, 90])
                        dpg.add_input_text(pos=[250, 90], width=300, tag='Radial_Derivative_Gain_Value')
                        dpg.add_button(label='Load Radial Gains', pos=[250, 130], width=300, height=30, tag="Btn_Load_Radial_Gains")
                        dpg.bind_item_theme("Btn_Load_Radial_Gains", GUI_constants.THEME_BTN_ENABLED_WHITE)					
                        dpg.add_text('Proportional Contribution', pos=[20, 200])
                        dpg.add_input_text(pos=[250, 200], width=300, tag='Radial_Proportional_Contribution_Value')
                        dpg.add_text('Integral Contribution', pos=[20, 240])
                        dpg.add_input_text(pos=[250, 240], width=300, tag='Radial_Integral_Contribution_Value')
                        dpg.add_text('Derivative Contribution', pos=[20, 280])
                        dpg.add_input_text(pos=[250, 280], width=300, tag='Radial_Derivative_Contribution_Value')
                        dpg.add_text('Closed-Loop Control', pos=[20, 330])
                        dpg.add_checkbox(pos=[250, 330], default_value=True, tag='Set_Radial_Closed-Loop_Control')
                        dpg.add_text('Proportional on Measurement', pos=[20, 370])
                        dpg.add_checkbox(pos=[250, 370], default_value=True, tag='Set_Radial_Proportional_on_Measurement')

                    dpg.add_text('Axial Loading PID Gains', pos=[20, 500], tag="Axial_Loading_PID_Gains")
                    dpg.bind_item_font("Axial_Loading_PID_Gains", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[10, 540], width=600, height=400, border=False, tag="Window_2_Calibration"):
                        dpg.add_separator()
                        dpg.add_text('Proportional Gain', pos=[20, 10])
                        dpg.add_input_text(pos=[250, 10], width=300, tag='Axial_Proportional_Gain_Value')
                        dpg.add_text('Integral Gain', pos=[20, 50])
                        dpg.add_input_text(pos=[250, 50], width=300, tag='Axial_Integral_Gain_Value')
                        dpg.add_text('Derivative Gain', pos=[20, 90])
                        dpg.add_input_text(pos=[250, 90], width=300, tag='Axial_Derivative_Gain_Value')
                        dpg.add_button(label='Load Axial Gains', pos=[250, 130], width=300, height=30, tag="Btn_Load_Axial_Gains")
                        dpg.bind_item_theme("Btn_Load_Axial_Gains", GUI_constants.THEME_BTN_ENABLED_WHITE)					
                        dpg.add_text('Proportional Contribution', pos=[20, 200])
                        dpg.add_input_text(pos=[250, 200], width=300, tag='Axial_Proportional_Contribution_Value')
                        dpg.add_text('Integral Contribution', pos=[20, 240])
                        dpg.add_input_text(pos=[250, 240], width=300, tag='Axial_Integral_Contribution_Value')
                        dpg.add_text('Derivative Contribution', pos=[20, 280])
                        dpg.add_input_text(pos=[250, 280], width=300, tag='Axial_Derivative_Contribution_Value')
                        dpg.add_text('Closed-Loop Control', pos=[20, 330])
                        dpg.add_checkbox(pos=[250, 330], default_value=True, tag='Set_Axial_Closed-Loop_Control')
                        dpg.add_text('Proportional on Measurement', pos=[20, 370])
                        dpg.add_checkbox(pos=[250, 370], default_value=True, tag='Set_Axial_Proportional_on_Measurement')

                    dpg.add_text('BTR Sensor Calibration Report', pos=[670, 40], tag="BTR_Sensor_Calibration_Report")
                    dpg.bind_item_font("BTR_Sensor_Calibration_Report", GUI_constants.FONT_MEDIUM)
                    with dpg.child_window(pos=[660, 80], width=-1, height=350, border=False, tag="Window_3_Calibration"):
                        dpg.add_separator()
                        dpg.add_listbox(pos=[10, 20], width=-1, num_items=10, tag="List_Sensor_Calibration_Report")
                        dpg.bind_item_theme("List_Sensor_Calibration_Report", GUI_constants.THEME_BORDER)
                        dpg.add_button(label='Print Sensor Calibration Report', pos=[150, 280], width=300, height=30, tag="Btn_Print_Sensor_Calibration_Report")
                        dpg.bind_item_theme("Btn_Print_Sensor_Calibration_Report", GUI_constants.THEME_BTN_ENABLED_WHITE)
                        dpg.add_button(label='Add Sensor', pos=[500, 280], width=300, height=30, tag="Btn_Calibration_Report_Add_Sensor")
                        dpg.bind_item_theme("Btn_Calibration_Report_Add_Sensor", GUI_constants.THEME_BTN_ENABLED_WHITE)					
        
# HOW TO MAKE EVERYTHING KNOWN AS A GUI ELEMENT!
class testGUIElement(GUIElement):
    def __init__(self, name, status) -> None:
        self.name = name
        self._status = status

if __name__ == '__main__':
    
    GUI_fake_element = testGUIElement('test0', True)
    GUI_fake_element1 = testGUIElement('test1', True)
    GUI_fake_element2 = testGUIElement('test2', True)

    width = 1920
    height = 1080

    dpg.setup_dearpygui()
    dpg.create_viewport(title="PMR Metal Reactor Control System", width=width, height=height, small_icon=r"assets\images\PMR_logo.ico", large_icon=r"assets\images\PMR_logo.ico")
    dpg.set_viewport_decorated(True)

    with dpg.window(label="PMR Metal Reactor Control System", width=width, height=height, tag="Primary Window") as primary_window:
        GUI_Test = GUIBase(primary_window, GUI_elements=[GUI_fake_element, GUI_fake_element1, GUI_fake_element2], window_width=width, window_height=height)
        GUI_Test.build()

    dpg.set_primary_window(primary_window, True) 
    dpg.maximize_viewport()
    dpg.show_viewport()

    #while dpg.is_dearpygui_running():
    #    dpg.render_dearpygui_frame()
    
    dpg.start_dearpygui()
    dpg.destroy_context()
