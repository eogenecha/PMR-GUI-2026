#---------------------------------------------------------------------------------------------------
# GUI_Base 
# Class defining how to build the background GUI for the individual GUI elements to populate into
# Differs from GUI by the fact that GUI just ties everything together
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from __future__ import annotations

from logging import warning
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from utilities.settings import Settings as Setting
    from utilities.multiprocessing import MultiprocessPiping
    from resources.recording.recording import Recorder
    from resources.main.logging_manager import LoggingManager

if __name__ == '__main__': 
    # Only here if the user does not want to have to run main to configure the GUI Base functionality
    # This includes when the user does not want to have to initialize all the multiprocessing stuff
    # Summary: The user can run just GUI Base, instead of main
    import sys
    # adding the GUI base path to the path so it can find all the imports
    sys.path.append("c:/Users/tommy/OneDrive/Carleton/Fourth Year - Year 1/MAAE 4907/Project/VSCode/GUI Update/")
    
    import dearpygui.dearpygui as dpg
    dpg.create_context()
    
import dearpygui.dearpygui as dpg

from resources.GUI import GUI_constants
from resources.GUI.GUI_framework import GUIFramework
from resources.GUI.GUI_element import GUIElement, LimitDataDict, PlotDataDict, ReadoutsDict
from resources.LabJack.AIN import LabJackAIN
from resources.LabJack.DIO import LabJackDIO
from resources.LabJack.PWM import LabJackPWM
from resources.LabJack.thermocouple import Thermocouple
from resources.GUI.elements.PID_w_GUI import PIDController

from resources.GUI.elements.MAF import MAF
from resources.GUI.elements.gas_analyzer import GasAnalyzer
from resources.GUI.elements.relay import Relay
from resources.GUI.elements.throttle import Throttle
from resources.GUI.elements.PD_motor import PDMotor

from resources.GUI.elements.serial import SerialDevice
from resources.GUI.elements.CO2_meter import CO2Meter
from resources.GUI.elements.pressure_sensor import PressureSensor

from utilities.log import ChildLogging

import constants

from collections import deque
import time
import os
#---------------------------------------------------------------------------------------------------
#   Main Program
#---------------------------------------------------------------------------------------------------

class GUIBase(GUIElement):
    """
    Class defining how to build the background GUI for the individual GUI elements to populate into
    Differs from GUI Element and GUI Framework by the fact that GUI Base just ties everything together and creates the general structure of the GUI.

    GUI Base can be ran, like main.py to just test the GUI by itself without any Multiprocessing with fake readouts.
    See if __name__ == '__main__': at the end of the GUI Base definition.

    Parameters
    ----------
    GUI_elements : dict[str, GUIElement]
        List of GUI Elements, required because GUI Base acess them for the Overview plots
    GUI_elements_extended : list[GUIElement]
        Extended List of GUI Elements, used for the Status of the Extended GUI Element List
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    default_plot_len : int
        The default number of samples that are stored in the plot
    window_width : int
        The width of the Window to build for the GUI
    window_height : int
        The height of the Window to build for the GUI
    readout_update_rate : int
        The update rate of the readouts for the GUI
    test : bool
        Whether to put GUIBase in test mode (Currently Unused)
        
    """
    def __init__(self, 
                GUI_elements : dict[str, GUIElement],
                GUI_elements_extended : list[GUIElement],
                time_start : float,
                logger : ChildLogging,
                printer : Callable,
                default_plot_len : int = 6000,
                window_width : int = 1920,
                window_height : int = 1080,
                readout_update_rate : int = 10,
                test : bool = False) -> None:

        # Stuff needed to make the framework work properly
        self._define_settings()

        self.name = 'GUIBase'
        
        self._status = True

        self.tag_sys_status_button = self.name + 'status_button'
        
        self.limits : LimitDataDict = {}

        # Storing the parameters passed in
        self.GUI_elements = GUI_elements
        self.GUI_elements_extended = GUI_elements_extended

        self.printer = printer
        self.logger = logger

        # Vairiables only in the GUI, used to store values calculated or inferred 
        self.connected_components = []
        self.component_status = []

        for component in GUI_elements.values():
            self.connected_components.append(component.name) #Get each connected components name

        self._e_stop = False

        self.width = window_width
        self.height = window_height

        self.border_size =  8 # dpg.mvStyleVar_WindowPadding
        self.menu_bar_size = 26
        self.tab_size = 28
        #--------------------------Agri code
        self.log_events = [] #we need this list to be accessible after init executes for different methods of the GUIbase

        #Track critical alerts that are not resolved
        # Each alert will have a unique id so it doesn't keep spamming the same error
        self.active_limit_alerts = set() # 
        #--------------------------

        #self.width_small_character = 6.5
        #self.width_med_character = 9.5

        self.add_plot_times_called = 0

        self.alert_flash_timer = 0
        self.readout_update_rate = readout_update_rate

        self.tag_settings_file_load = "file_dialog_custom_settings_load"
        self.tag_settings_file_save = "file_dialog_custom_settings_save"

        # Default font
        dpg.bind_font(GUI_constants.FONT_SMALL)
        #dpg.bind_theme(GUI_constants.THEME_DRAG_YELLOW)

        self._define_readouts()

        self.GUI_attribute_names = self.readouts.keys()

        self.default_plot_len = default_plot_len

        self._define_plot_data()
        
        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start)

        self.test = test

    #-------------------------------------------------------------------------------------------------------
    #   DEFINING ATTRIBUTES THAT THE GUI BASE NEEDS TO MAKE THE STANDARD PLOTS ON THE OVERVIEW TABS
    #   -> Does this by knowing all the GUI elements and making properties to acess thier variables as its own
    #   These properties dont need setter attributes since they only need to read for the GUI Elements
    #-------------------------------------------------------------------------------------------------------
    
    #-------------------------------------------------------------------------------------------------------
    # GUI Element Accessor Property for _plot_drag()
    
    def _get_GUI_element(self, name : str):
        return self.GUI_elements[name]

    #-------------------------------------------------------------------------------------------------------
    # Pre-HX TC
    @property
    def pre_HX_TC_temp(self):
        return getattr(self.GUI_elements['Pre-HX TC'], 'AIN_converted')

    @pre_HX_TC_temp.getter
    def pre_HX_TC_temp(self):
        return getattr(self.GUI_elements['Pre-HX TC'], 'AIN_converted')

    #-------------------------------------------------------------------------------------------------------
    # Post-HX TC
    @property
    def post_HX_TC_temp(self):
        return getattr(self.GUI_elements['Post-HX TC'], 'AIN_converted')

    @post_HX_TC_temp.getter
    def post_HX_TC_temp(self):
        return getattr(self.GUI_elements['Post-HX TC'], 'AIN_converted')
    
    #-------------------------------------------------------------------------------------------------------
    # Reactor TC
    @property
    def reactor_TC_temp(self):
        return getattr(self.GUI_elements['Reactor TC'], 'AIN_converted')

    @reactor_TC_temp.getter
    def reactor_TC_temp(self):
        return getattr(self.GUI_elements['Reactor TC'], 'AIN_converted')
    
    #-------------------------------------------------------------------------------------------------------
    # Pre Filter Pressure
    @property
    def pre_filter_pressure(self):
        return getattr(self.GUI_elements['Pre-F Pres'], 'pressure')

    @pre_filter_pressure.getter
    def pre_filter_pressure(self):
        return getattr(self.GUI_elements['Pre-F Pres'], 'pressure')

    #-------------------------------------------------------------------------------------------------------
    # Post Filter Pressure
    @property
    def post_filter_pressure(self):
        return getattr(self.GUI_elements['Post-F Pres'], 'pressure')

    @post_filter_pressure.getter
    def post_filter_pressure(self):
        return getattr(self.GUI_elements['Post-F Pres'], 'pressure')
    
    #-------------------------------------------------------------------------------------------------------
    # MAF
    @property
    def mass_air_flow(self):
        return getattr(self.GUI_elements['MAF'], 'AIN_converted')

    @mass_air_flow.getter
    def mass_air_flow(self):
        return getattr(self.GUI_elements['MAF'], 'AIN_converted')

    #-------------------------------------------------------------------------------------------------------
    # PD
    @property
    def mass_powder_flow(self):
        return getattr(self.GUI_elements['PD Motor'], 'powder_flow')

    @mass_powder_flow.getter
    def mass_powder_flow(self):
        return getattr(self.GUI_elements['PD Motor'], 'powder_flow')


    #-------------------------------------------------------------------------------------------------------
    # Reactor CO2
    @property
    def reactor_CO2(self):
        return getattr(self.GUI_elements['Reactor CO2'], 'CO2')

    @reactor_CO2.getter
    def reactor_CO2(self):
        return getattr(self.GUI_elements['Reactor CO2'], 'CO2')


    #-------------------------------------------------------------------------------------------------------
    # O2
    @property
    def O2(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_O2')

    @O2.getter
    def O2(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_O2')

    #-------------------------------------------------------------------------------------------------------
    # NOX
    @property
    def NOX(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_NOX')

    @NOX.getter
    def NOX(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_NOX')

    #-------------------------------------------------------------------------------------------------------
    # CO
    @property
    def CO(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_CO')

    @CO.getter
    def CO(self):
        return getattr(self.GUI_elements['Gas Analyzer'], 'AIN_converted_CO')

    #-------------------------------------------------------------------------------------------------------
    # e-stop
    @property
    def e_stop(self):
        """
        The e-stop button property to load the default settings on set
        """
        return self._e_stop

    @e_stop.setter
    def e_stop(self, value : bool):
        self._e_stop = not value # account for flip in e_stop_callback
        self.e_stop_callback()

    @e_stop.getter
    def e_stop(self):
        return self._e_stop

    def _define_readouts(self):
        """
        GUI Base has no intrisic readouts as of yet, but things that should be calculated from multiple components can be
        implemented by making properties to acess the values from the elements then doing math on them

        Ex: Lambda (Air to Fuel ratio) calculations need O2 and Fuel Flow and Air flow probably

        'pre_HX_TC_temp' : ('Pre-HX Temp', 'Temperature', '[°C]', 'Analog', ('%.1f',)),
        'post_HX_TC_temp' : ('Post-HX Temp', 'Temperature', '[°C]', 'Analog', ('%.1f',)),
        'reactor_TC_temp' : ('Reactor Temp', 'Temperature', '[°C]', 'Analog', ('%.1f',)),
        
        'O2' : ('O2', 'Concentration', '[%O2]', 'Analog', ('%.1f',)),
        'CO' : ('CO', 'Concentration', '[ppm]', 'Analog', ('%.1f',)),
        'NOX' : ('NOX', 'Concentration', '[ppm]', 'Analog', ('%.1f',)),

        'mass_powder_flow' : ('PD Powder', 'Flow', '[g/s]', 'Drag Float', ('%.1f',)),
        """

        self.readouts : ReadoutsDict = {
        }

    def _define_plot_data(self):
        """
        This is the main plot on the Overview page definition
        """

        self.plot_data : PlotDataDict = {
            'Temperature' : {'Pre-HX TC Temperature' :  ('pre_HX_TC_temp', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                             'Post-HX TC Temperature' :  ('post_HX_TC_temp', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                             'Reactor TC Temperature' :  ('reactor_TC_temp', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),},
            
            'Emissions' : {'Gas Analyzer O2' :  ('O2', 'Concentration', '[%O2]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                           'Gas Analyzer CO' :  ('CO', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                           'Gas Analyzer NOX' :  ('NOX', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),},

            'Flow' : {'PD Powder Flow' :  ('mass_powder_flow', 'Flow', '[g/s]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                      'MAF MAF' :  ('mass_air_flow', 'Flow', '[g/s]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),},

            'Pressure' : {'Pre-F Pres Pressure' :  ('pre_filter_pressure', 'Pressure', '[kPa]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                          'Post-F Pres Pressure' :  ('post_filter_pressure', 'Pressure', '[kPa]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),}

        }
    
    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.Main.GUIBase

        self.setting_readouts : ReadoutsDict = {
        }

    def post_init_def_settings(self, Main_Settings : Setting, Recording : Recorder, Logging : LoggingManager, Main_to_IO_Pipe : MultiprocessPiping, Main_to_Cal_Pipe : MultiprocessPiping):
        """
        This is used to initialize things into GUIBase that cant be passed into the __init__ because they have to be defined afterwards

        The only one for now is settings from the main, so the Settings function can be acessed by GUIBase, since Settings needs GUIBase as well
        The pipes to use with the settings are passed in here as well since they also are only used with the settings, as well as the main Recording
        and logging
        """

        self.Main_Settings = Main_Settings
        self.Recording = Recording
        self.Logging = Logging

        self.Main_to_IO_Pipe = Main_to_IO_Pipe
        self.Main_to_Cal_Pipe = Main_to_Cal_Pipe

        # Initialize the settings file dialog windows
        self._settings_file_dialog()
    
    def _save_settings_callback(self, sender : int | str, app_data : None, user_data : None) -> None:
        """
        Wrapper for self.Main_Settings.save_settings(), to account for callback variables
        """

        self.Main_Settings.save_settings()

        self.Main_to_IO_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_SAVE)
        self.Main_to_Cal_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_SAVE)
        
        self.logger.log(self.logger.INFO, "Settings Saved")
        self.printer("Settings Saved")
        self.GUI_Framework.popup_message("Settings Saved to path: " + os.path.join(os.path.abspath(os.getcwd()), constants.Settings.Main.JSON_LOC.split("main_settings")[0]), "Save Information:")
        #Agri code 
        #Record the event in our GUI logs tab
        self.notify_user("Settings saved successfully", "success")

    def _load_settings_callback(self, sender : int | str, app_data : None, user_data : None) -> None:
        """
        Wrapper for self.Main_Settings.load_settings(), to account for callback variables
        """
        #-Agri code
        warning = self.Main_Settings.load_settings()
        
        #self.Main_Settings.load_settings()

        self.Main_to_IO_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD)
        self.Main_to_Cal_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD)

        self.logger.log(self.logger.INFO, "Settings Loaded")
        self.printer("Settings Loaded")
        self.GUI_Framework.popup_message("Settings Loaded from path: " + os.path.join(os.path.abspath(os.getcwd()), constants.Settings.Main.JSON_LOC.split("main_settings")[0]), "Load Information:")
         # Record the loading operation in the GUI Logs tab. Agri code
        self.notify_user(warning or "GUI settings loaded successfully", "warning" if warning else "success")

    def _default_load_settings_callback(self, sender : int | str, app_data : None, user_data : None) -> None:
        """
        Wrapper for self.Main_Settings.load_settings(), to account for callback variables
        """
         #-Agri code
        warning = self.Main_Settings.load_settings(default=True)

        #self.Main_Settings.load_settings(default=True)

        self.Main_to_IO_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD_DEFAULT)
        self.Main_to_Cal_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD_DEFAULT)

        self.logger.log(self.logger.INFO, "Default Settings Loaded")
        self.printer("Default Settings Loaded")
        self.notify_user(warning or "Default GUI settings loaded", "warning" if warning else "success",
                                 show_popup=bool(warning) or not self._e_stop)

    def _change_recording_callback(self, sender : int | str, app_data : None, user_data : None) -> None:
        """
        Wrapper for self.Recording.enable, to account for callback variables
        """
       

        self.Recording.enabled = not self.Recording._enabled

        dpg.configure_item("System_Settings_Recording_Button", label=self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'))
        dpg.configure_item("Menu_Recording_Item", label=self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'))
        
        self.logger.log(self.logger.INFO, "Recording : ", self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'))
        self.printer("Recording : ", self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'))
        #-Agri code
        self.notify_user("Recording " + self.bool_text_conversion(self.Recording._enabled, 'enabled/disabled'))

    def _change_logging_callback(self, sender : int | str, app_data : None, user_data : None) -> None:
        """
        Wrapper for self.Logging, to account for callback variables
        """
        if self.Logging.logging_enabled:
            text = "Enabled"
        else:
            text = "Disabled"
        
        self.logger.log(self.logger.INFO, "Logging " + text)
        self.printer("Logging " + text)

        if self.Logging.logging_enabled:
            self.Logging.disable_logging()
        else:
            self.Logging.enable_logging()

        dpg.configure_item("System_Settings_Logging_Button", label=self.bool_text_conversion(self.Logging.logging_enabled, 'Enabled/Disabled'))
        dpg.configure_item("Menu_Logging_Item", label=self.bool_text_conversion(self.Logging.logging_enabled, 'Enabled/Disabled'))
        #-Agri code
        self.notify_user("Logging " + self.bool_text_conversion(self.Logging.logging_enabled, 'enabled/disabled'))

    def _load_custom_settings_callback(self, sender : int | str, app_data : dict[str, Any], user_data : None):
        """
        Loads a custom .json settings file into the processes
        """
        
        file_path : str = app_data['file_path_name']

        #Agri code
        warning = self.Main_Settings.load_settings(os.path.join(file_path, constants.Settings.Main.JSON_LOC.split('\\')[-1]))
        
        #self.Main_Settings.load_settings(os.path.join(file_path, constants.Settings.Main.JSON_LOC.split('\\')[-1]))

        self.Main_to_IO_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD_CUSTOM, os.path.join(file_path, constants.Settings.IO.JSON_LOC.split('\\')[-1]))
        self.Main_to_Cal_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_LOAD_CUSTOM, os.path.join(file_path, constants.Settings.Calculations.JSON_LOC.split('\\')[-1]))

        self.logger.log(self.logger.INFO, "Custom Settings Loaded From: ", file_path)
        self.printer("Custom Settings Loaded From: ", file_path)
        self.GUI_Framework.popup_message("Custom Settings Loaded From: " + file_path, "Load Information:")
        self.notify_user(warning or "Custom GUI settings loaded from " + file_path, "warning" if warning else "success")

    def _save_custom_settings_callback(self, sender : int | str, app_data : dict[str, Any], user_data : None):
        """
        Save a custom .json settings file for all processes, at the directory selected
        """

        file_path : str = app_data['file_path_name']
        
        self.Main_Settings.save_settings(os.path.join(file_path, constants.Settings.Main.JSON_LOC.split('\\')[-1]))

        self.Main_to_IO_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_SAVE_AS, os.path.join(file_path, constants.Settings.IO.JSON_LOC.split('\\')[-1]))
        self.Main_to_Cal_Pipe.setup_pipe_send(constants.Commands.Settings.SETTINGS_SAVE_AS, os.path.join(file_path, constants.Settings.Calculations.JSON_LOC.split('\\')[-1]))

        self.logger.log(self.logger.INFO, "Custom Settings Saved to: ", file_path)
        self.printer("Custom Settings Saved to: ", file_path)
        self.GUI_Framework.popup_message("Custom Settings Saved to: " + file_path, "Save Information:")
        #-Agri code
        self.notify_user("Custom settings saved to " + file_path, "success")

    def _settings_file_dialog(self):
        """
        A file explorer to pick the settings to load into the GUI or to save the settings to

        Settings loaded must be labeled correctly according to the constants file JSON LOC, by default:
        calculation_settings.json
        io_settings.json
        main_settings.json
        """

        with dpg.file_dialog(directory_selector=False, show=False, callback=self._load_custom_settings_callback, tag=self.tag_settings_file_load, width=800 ,height=500):
            dpg.add_file_extension(".*")
            dpg.add_file_extension("", color=(150, 255, 150, 255))
            dpg.add_file_extension(".py", color=(0, 255, 0, 255), custom_text="[Python]")
            dpg.add_file_extension(".json", color=(0, 0, 0, 255), custom_text="[JSON]")
            dpg.add_file_extension(".log", color=(0, 255, 0, 255), custom_text="[LOG]")
            dpg.add_file_extension(".txt", color=(255, 255, 255, 255), custom_text="[Text]")


        with dpg.file_dialog(directory_selector=False, show=False, callback=self._save_custom_settings_callback, tag=self.tag_settings_file_save, width=800 ,height=500):
            dpg.add_file_extension(".*")
            dpg.add_file_extension("", color=(150, 255, 150, 255))
            dpg.add_file_extension(".py", color=(0, 255, 0, 255), custom_text="[Python]")
            dpg.add_file_extension(".json", color=(0, 0, 0, 255), custom_text="[JSON]")
            dpg.add_file_extension(".log", color=(0, 255, 0, 255), custom_text="[LOG]")
            dpg.add_file_extension(".txt", color=(255, 255, 255, 255), custom_text="[Text]")

    
    def bool_text_conversion(self, value : bool, true_false_str : str):
        """
        Converts True/False to the strings in true_false_str

        Ex: true_false_str = 'On/Off' -> if True, returns 'On', else if False, returns 'Off'
        """
        if value:
            return true_false_str.split('/')[0]
        else:
            return true_false_str.split('/')[1]

    def e_stop_callback(self):
        """
        When the E-Stop is pressed, this callback shuts the system down by loading default settings into the system
        """
        self._e_stop = not self._e_stop # Flip the E Stop State

        if self._e_stop: # If e-stop enabled then load default settings to turn off everything (Blower, Powder, etc..)
            self._default_load_settings_callback('', None, None)
            dpg.bind_item_theme(self.tag_e_stop, GUI_constants.THEME_BTN_ENABLED_RED)
            dpg.configure_item(self.tag_e_stop, label='Reset E-Stop')
            #agri code
            self.notify_user("E-stop activated", "warning")

        else: # Reset the button to the default look
            dpg.bind_item_theme(self.tag_e_stop, GUI_constants.THEME_BTN_ENABLED)
            dpg.configure_item(self.tag_e_stop, label='E-Stop')
            self.notify_user("E-stop reset", "info")

    def check_status(self):
        """
        Goes through each GUI Element and checks if it is working properly by checking the status attribute
        """
        self._status = True

        for component in self.GUI_elements.values():
            #self.component_status.append(component.status) # Get each connected components status
            self._status &= component._status      

        self.status = self._status

    def update_GUI_readouts(self):
        """
        update_GUI_readouts updates the settings and readouts for this GUI Element
        """
         #New code Agri
        self.GUI_Framework.update_notification()
        self.update_logs()

        self.update_connections_images_settings()
        # Reactivate these if you add readouts to GUIBase
        #self.GUI_Framework.update_readouts()
        #self.GUI_Framework.update_settings()
        #self.GUI_Framework.update_readout_theme()

        self.check_status()

    def update_GUI_plots(self, update_rate : float):
        """
        Updates all the plots in this element of the GUI
        """
        self.GUI_Framework.update_plots(update_rate)

    def update_connections_images_settings(self):
        """
        Updates the images on each settings page to be populated with the current connections
        """
        # Goes through all GUI Elements settings tab
        for element in self.GUI_elements.values():
            connection_diagram_tag_dict = element.GUI_Framework.tag_text_connections_diagram
            #self.printer('connection_diagram_tag_dict', connection_diagram_tag_dict)

            # Reset every frame
            for text in connection_diagram_tag_dict.values():
                dpg.configure_item(text, default_value='')

            COM_dict : dict[str, int] = dict() # Translates what COM numbers correspond to which positions
            # For every element in the extended list (Includes nested elements)
            for element_1 in self.GUI_elements_extended:
                if element.GUI_Framework.image_type == element_1.GUI_Framework.image_type:
                    # If they are the same type (LJ or COM), then update the image with the position of thier COM / LJ register
                    element_1.GUI_Framework.update_connections_img_text(connection_diagram_tag_dict, self.LJ_image_pos_lookup_resized, self.COM_image_pos_lookup_resized, COM_dict)


    def create_texture_registry(self):
        """
        Creates the texture registry to load images into dpg textures that can be displayed
        """
        # Storing Strings in Variables
        self.tag_image_logo = "img_logo_tag"
        self.tag_image_block_diagram = "img_block_diagram_tag"
        self.tag_image_LJ_diagram = "img_LJ_diagram_tag"
        self.tag_image_COM_diagram = "img_COM_diagram_tag"

        # PMR Logo
        width, height, channels, data = dpg.load_image(r"assets\images\PMR_Logo.png")
        with dpg.texture_registry(show=False):
            dpg.add_static_texture(width=width, height=height, default_value=data, tag=self.tag_image_logo)

        # System Block Diagram
        width, height, channels, data = dpg.load_image(r"assets\images\Grey Outline Block Diagram.png")
        with dpg.texture_registry(show=False):
            dpg.add_static_texture(width=width, height=height, default_value=data, tag=self.tag_image_block_diagram)

        # LabJack Diagram
        self.LJ_img_original_width, self.LJ_img_original_height, channels, data = dpg.load_image(r"assets\images\LabJack_Diagram.png")
        with dpg.texture_registry(show=False):
            dpg.add_static_texture(width=self.LJ_img_original_width, height=self.LJ_img_original_height, default_value=data, tag=self.tag_image_LJ_diagram)

        
        # COM Port Diagram
        self.COM_img_original_width, self.COM_img_original_height, channels, data = dpg.load_image(r"assets\images\USB_Hub_COM_Ports.png")
        with dpg.texture_registry(show=False):
            dpg.add_static_texture(width=self.COM_img_original_width, height=self.COM_img_original_height, default_value=data, tag=self.tag_image_COM_diagram)

    def resize_callback(self):
        """
        The callback called when the window is resized

        Makes sure that things are still in the correct positions when a resize is done
        """
        
        self.width = dpg.get_viewport_client_width()
        self.height = dpg.get_viewport_client_height()
        
        
        # E Stop window resize so it always appears on top
        e_stop_window_height = (self.sw_e_stop_height + 20 + self.sw_y_step)
        dpg.configure_item(self.tag_e_stop_window, pos=[self.border_size, self.height - (e_stop_window_height + self.border_size)], height=e_stop_window_height)
        dpg.configure_item(self.tag_status_window, height=self.height - (e_stop_window_height + 2*self.border_size + self.menu_bar_size))        
        

        # Controller Tab Image Resize
        self.ctrl_block_diagram_img_width = self.width - (self.sw_width + 4*self.border_size)
        self.ctrl_block_diagram_img_height = (self.ctrl_block_diagram_img_width*self.ctrl_block_diagram_img_size[1])//self.ctrl_block_diagram_img_size[0]
        
        dpg.configure_item(self.tag_tab_controller_block_diagram_child_window, width=self.ctrl_block_diagram_img_width, height=self.ctrl_block_diagram_img_height)
        dpg.configure_item(self.tag_tab_controller_block_diagram_image, width=self.ctrl_block_diagram_img_width, height=self.ctrl_block_diagram_img_height)

        for element in self.GUI_elements.values():
            # Do the defult callback
            element.GUI_Framework.callback_resize(self.width, self.height)

            # Change the position of the window with the controller in it and scale the size
            if hasattr(element.GUI_Framework, "tag_controller_tab_window"): # Not all GUI elements are on the controller page, so check
                controller_scale_ratio = self.ctrl_block_diagram_img_width/self.ctrl_block_diagram_img_size[1]
                dpg.configure_item(element.GUI_Framework.tag_controller_tab_window, pos=((element.pos[0] + self.control_window_width/2)*controller_scale_ratio - self.control_window_width/2, element.pos[1]*controller_scale_ratio)) # Cant change witdh without chanign text positions of all , width=self.control_window_width*controller_scale_ratio

            # Update the Connection Diagrams in the settings tabs, for the new size of the window
            
            settings_connection_diagram_height = self.height - (3*GUI_constants.SIZE_TAB + 4*GUI_constants.SIZE_BORDER + GUI_constants.SIZE_MENU_BAR + element.GUI_Framework.y_image_offset)
            # Resize the Image
            dpg.configure_item(element.GUI_Framework.tag_tab_settings_img, height=settings_connection_diagram_height, width=int(settings_connection_diagram_height * element.GUI_Framework.image_aspect_ratio_w_h))
            
            if element.GUI_Framework.image_type == 'LJ':
                pos_lookup = self.LJ_image_pos_lookup
                size_ratio = (settings_connection_diagram_height/self.LJ_img_original_height)
            else:
                pos_lookup = self.COM_image_pos_lookup
                size_ratio = (settings_connection_diagram_height/self.COM_img_original_height)

            # Change the Position of all text on the image so it scales with the image size
            for key, text_tag in element.GUI_Framework.tag_text_connections_diagram.items():
                if element.GUI_Framework.image_type == 'LJ':
                    x_pos, y_pos = pos_lookup[key]
                    
                    #print('LJ Resized' + key , (int(x_pos * (size_ratio) - x_offset), int(y_pos * (size_ratio))))
                    x_pos_new = int(x_pos * (size_ratio)) + element.GUI_Framework.x_image_offset
                    y_pos_new = int(y_pos * (size_ratio)) + element.GUI_Framework.y_image_offset
                    dpg.configure_item(text_tag, pos=(x_pos_new, y_pos_new))

                    # Update dict
                    self.LJ_image_pos_lookup_resized[key] = (x_pos_new, y_pos_new)
                
                else:
                    pos_COM, pos_label = pos_lookup[key[-1]]
                    if 'element_label' in key:
                        pos : tuple[int, int] = pos_COM # pyright: ignore[reportAssignmentType]
                        index = 1
                    else:
                        pos : tuple[int, int] = pos_label # pyright: ignore[reportAssignmentType]
                        index = 0
                    #print(x_offset)
                    x_pos_new = int(pos[0] * (size_ratio)) + element.GUI_Framework.x_image_offset
                    y_pos_new = int(pos[1] * (size_ratio)) + element.GUI_Framework.y_image_offset
                    dpg.configure_item(text_tag, pos=(x_pos_new, y_pos_new))
                    
                    # Update dict
                    self.COM_image_pos_lookup_resized[key[-1]][index] = (x_pos_new, y_pos_new)

    def build_status(self, parent : int | str, pos : tuple[int, int], text_x_pos : int = 15, value_x_pos : int = 195, button_width : int = 75, button_height : int = 25):
        """
        This is the status window in the left side of the GUI saying the status of everything initialized
        This is a template for what that status should involve
        """

        with dpg.group(parent=parent, pos=pos):
            dpg.add_text('System State', pos=[text_x_pos, pos[1]])
            if self.status:
                text = "Connected"
                colour = GUI_constants.THEME_BTN_READOUT_GREEN
            else:
                text = "Disconnected"
                colour = GUI_constants.THEME_BTN_READOUT_RED

            dpg.add_button(label=text, pos=[value_x_pos, pos[1]], width=button_width, height=button_height, tag=self.tag_sys_status_button, enabled=False)
            dpg.bind_item_theme(self.tag_sys_status_button, colour)


    def build_status_window(self):
        """
        Builds the left hand status window of the GUI, this includes the main E-Stop as well as the individual component statuses
        """
        #---------------------------------------------------------------------------------------------------
        #   Left Side of Program Status Window
        #---------------------------------------------------------------------------------------------------
        
        sw_width = 300
        self.sw_width = sw_width

        sw_height = self.height

        sw_header_x_pos = 10 # Header Label X position
        self.sw_header_x_pos = sw_header_x_pos
        sw_text_x_pos = 15 # Text Label
        self.sw_text_x_pos = sw_text_x_pos

        sw_button_height = 25 # Height of value readouts
        self.sw_button_height = sw_button_height

        sw_button_width = 75 # Width of value readouts
        self.sw_button_width = sw_button_width

        sw_value_x_pos = sw_width - sw_button_width - 3*sw_text_x_pos # Default 200 Value for text readout positions
        self.sw_value_x_pos = sw_value_x_pos

        sw_y_pos = 0 # Status window Y position to keep track where to place GUI elements
        sw_y_step = 10 + sw_button_height
        self.sw_y_step = sw_y_step # Needed for resize callback so needs to be class-level scope

        #------------------------------- Main Power / E-Stop ------------------------------------
        sw_e_stop_width = 280
        sw_e_stop_height = 100 
        self.sw_e_stop_height = sw_e_stop_height # Needs to be self. here since used in class level resize callback as well

        e_stop_window_height = sw_e_stop_height + 20 + sw_y_step  
        
        self.tag_e_stop = 'E_stop_Button'
        self.tag_e_stop_text = 'E_stop_text'

        self.tag_e_stop_window = "e_stop_window"
        self.tag_status_window = "status_window"

        with dpg.child_window(pos=[self.border_size, dpg.get_viewport_client_height() - (e_stop_window_height + self.border_size)], width=sw_width, height=e_stop_window_height, no_scrollbar=True, no_scroll_with_mouse=True, tag=self.tag_e_stop_window) as e_stop_window:
            e_stop_y_pos = 10
            dpg.add_text('E-STOP', pos=[sw_header_x_pos, e_stop_y_pos], tag=self.tag_e_stop_text)
            dpg.bind_item_font(self.tag_e_stop_text, GUI_constants.FONT_MEDIUM)
            e_stop_y_pos += sw_y_step

            dpg.add_button(label='E-Stop', pos=[sw_header_x_pos, e_stop_y_pos], width=sw_e_stop_width, height=sw_e_stop_height, tag=self.tag_e_stop, enabled=True, callback=self.e_stop_callback) #self.bool_text_conversion(self.e_stop, 'On/Off')
            dpg.bind_item_theme(self.tag_e_stop, GUI_constants.THEME_BTN_READOUT_RED)
            dpg.bind_item_font(self.tag_e_stop, GUI_constants.FONT_BIG)
        
        with dpg.child_window(width=sw_width, height=dpg.get_viewport_client_height() - (e_stop_window_height + self.border_size), tag=self.tag_status_window, no_scrollbar=True, no_scroll_with_mouse=True) as status_window:
            
            sw_logo_width = sw_width - 2*sw_header_x_pos
            sw_logo_height = int(sw_logo_width/3)

            sw_img_border_spacing = 4

            with dpg.child_window(width=sw_logo_width + sw_img_border_spacing, height=sw_logo_height + sw_img_border_spacing, no_scrollbar=True, no_scroll_with_mouse=True) as logo_window:
                dpg.add_image(self.tag_image_logo, pos=[int(sw_img_border_spacing/2), int(sw_img_border_spacing/2)], height=sw_logo_height, width=sw_logo_width)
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

            self.tag_alert_child_window = "Status_Window_Alert_Child_Window"
            sw_header_x_pos = sw_header_x_pos - self.border_size
            sw_text_x_pos = sw_text_x_pos - self.border_size

            with dpg.child_window(width=sw_width, always_auto_resize=True, pos=[0, sw_y_pos], border=False, always_use_window_padding=True):
                #------------------------------- Alerts ------------------------------------
                # This shows if there are any measurements getting close to thier limits or detected errors
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=sw_header_x_pos - self.border_size)
                    dpg.add_text('Alerts', tag="Alert_Status_Text")
                    dpg.bind_item_font("Alert_Status_Text", GUI_constants.FONT_MEDIUM)

                with dpg.child_window(width=sw_value_x_pos + sw_button_width + 2*self.border_size, auto_resize_y=True, no_scrollbar=True, no_scroll_with_mouse=True, tag=self.tag_alert_child_window, border=True):
                    dpg.bind_item_theme(self.tag_alert_child_window, GUI_constants.THEME_ALERT_FLASH_DEFAULT)

                with dpg.child_window(width=sw_width - 3*self.border_size, auto_resize_y=True, no_scrollbar=True, no_scroll_with_mouse=True, border=False) as status_cw:
                    sw_y_pos = 0
                    #------------------------------- System Status ------------------------------------
                    # This shows whether the system as a whole is functioning correctly and provides a summary
                    dpg.add_text('System Status', pos=[sw_header_x_pos, sw_y_pos], tag="System_Status_Text")
                    dpg.bind_item_font("System_Status_Text", GUI_constants.FONT_MEDIUM)
                    sw_y_pos += sw_y_step

                    self.build_status(status_cw, pos=(0, sw_y_pos), button_width=sw_button_width, button_height=sw_button_height, value_x_pos=sw_value_x_pos, text_x_pos=sw_text_x_pos)
                    sw_y_pos += sw_y_step

                    #------------------------------- System Settings ------------------------------------
                    dpg.add_text('System Settings', pos=[sw_header_x_pos, sw_y_pos], tag="System_Settings_Header")
                    dpg.bind_item_font("System_Settings_Header", GUI_constants.FONT_MEDIUM)
                    sw_y_pos += sw_y_step

                    dpg.add_text('Save Settings', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Save_Settings")
                    dpg.add_button(label='Save', pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="System_Settings_Save_Settings_Button", enabled=True, callback=self._save_settings_callback)
                    dpg.bind_item_theme("System_Settings_Save_Settings_Button", GUI_constants.THEME_BTN_READOUT)
                    sw_y_pos += sw_y_step

                    dpg.add_text('Load Settings', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Load_Settings")
                    dpg.add_button(label='Load', pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="System_Settings_Load_Button", enabled=True, callback=self._load_settings_callback)
                    dpg.bind_item_theme("System_Settings_Load_Button", GUI_constants.THEME_BTN_READOUT)
                    sw_y_pos += sw_y_step
                    
                    dpg.add_text('Recording Status', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Recording")
                    if not self.test:
                        dpg.add_button(label=self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'), pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="System_Settings_Recording_Button", enabled=True, callback=self._change_recording_callback)
                        dpg.bind_item_theme("System_Settings_Recording_Button", GUI_constants.THEME_BTN_READOUT)
                    sw_y_pos += sw_y_step
                    
                    dpg.add_text('Logging Status', pos=[sw_text_x_pos, sw_y_pos], tag="System_Settings_Logging")
                    if not self.test:
                        dpg.add_button(label=self.bool_text_conversion(self.Logging.logging_enabled, 'Enabled/Disabled'), pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="System_Settings_Logging_Button", enabled=True, callback=self._change_logging_callback)
                        dpg.bind_item_theme("System_Settings_Logging_Button", GUI_constants.THEME_BTN_READOUT)
                    sw_y_pos += sw_y_step

                    #------------------------------- Control System Status ------------------------------------
                    # Main Label
                    dpg.add_text('Control System', pos=[sw_header_x_pos, sw_y_pos], tag="Control_System_Text")
                    dpg.bind_item_font("Control_System_Text", GUI_constants.FONT_MEDIUM)
                    sw_y_pos += sw_y_step

                    # Each Systems status below (Control System GUI BUILD)
                    dpg.add_text('PLACEHOLDER', pos=[sw_text_x_pos, sw_y_pos], tag="Control_System_Text_PLACEHOLDER")
                    dpg.add_button(label="PLACEHOLDER", pos=[sw_value_x_pos, sw_y_pos], width=sw_button_width, height=sw_button_height, tag="Control_System_Button_PLACEHOLDER", enabled=False)
                    dpg.bind_item_theme("Control_System_Button_PLACEHOLDER", GUI_constants.THEME_BTN_READOUT)
                    sw_y_pos += sw_y_step

                    #------------------------------- Component Status ------------------------------------
                    # This lists whether certain components are connected properly and enabled
                    # Main Label
                    dpg.add_text('Component Status', pos=[sw_header_x_pos, sw_y_pos], tag="Component_Status_Text")
                    dpg.bind_item_font("Component_Status_Text", GUI_constants.FONT_MEDIUM)
                    sw_y_pos += sw_y_step
                    
                    # Each Systems status below
                    for component in self.GUI_elements_extended: #.values()
                        component.build_status(status_cw, (0, sw_y_pos), sw_text_x_pos, sw_value_x_pos, sw_button_width, sw_button_height)
                        sw_y_pos += sw_y_step
            
    def update_limit_alerts(self):
        """
        Updates the alerts section of the status window to show when readouts surpass thier limits
        """
        # Delete everything from last frame
        dpg.delete_item(self.tag_alert_child_window, children_only=True)
        
        # Used to decide if we flash the border
        alert_present = False

        for element in self.GUI_elements.values():
            #print(element.name, ' alert readings: ', element.GUI_Framework.alert_readouts)
            for attribute, alert_bool in element.GUI_Framework.alert_readouts.items():
                #Agri code - add the alert to the active alerts set if it is not already there, and remove it if it is no longer an alert
                alert_key = (element.name, attribute)
                if alert_bool and alert_key not in self.active_limit_alerts:
                    self.active_limit_alerts.add(alert_key)
                    self.notify_user(f"{element.name}: {element.readouts[attribute][0]} outside limits", "warning")
                elif not alert_bool and alert_key in self.active_limit_alerts:
                    self.active_limit_alerts.remove(alert_key)
                    self.notify_user(f"{element.name}: {element.readouts[attribute][0]} alert cleared", "info")
                    #---------------------
                if alert_bool:
                    with dpg.group(horizontal=True, parent=self.tag_alert_child_window):
                        dpg.add_spacer(width=self.sw_text_x_pos - 2*self.border_size)
                        text = element.readouts[attribute][0] + ' ' + element.readouts[attribute][2]
                        dpg.add_text(text)
                        dpg.add_spacer(width=self.sw_value_x_pos - int(2*self.border_size + self.sw_text_x_pos + dpg.get_text_size(text, font=GUI_constants.FONT_SMALL)[0])) 
                        alert = dpg.add_button(label=str(round(getattr(element, attribute), 2)), width=self.sw_button_width, height=self.sw_button_height, enabled=False)
                        dpg.bind_item_theme(alert, GUI_constants.THEME_BTN_READOUT_RED)

                    alert_present = True
        
        if alert_present:
            self._alert_border_flash()
        else:
            dpg.bind_item_theme(self.tag_alert_child_window, GUI_constants.THEME_ALERT_FLASH_DEFAULT)


    def _alert_border_flash(self):
        """
        Flashes the border of the alert area to show the user there is alerts in there
        """

        if not (self.alert_flash_timer % (self.readout_update_rate*2)):
            dpg.bind_item_theme(self.tag_alert_child_window, GUI_constants.THEME_ALERT_FLASH)
            self.alert_flash_timer = 0
        elif not (self.alert_flash_timer % self.readout_update_rate):
            dpg.bind_item_theme(self.tag_alert_child_window, GUI_constants.THEME_ALERT_FLASH_DEFAULT)
        
        self.alert_flash_timer += 1


    def build_menu_bar(self):
        """
        Build the menu bar at the top of the program
        """
        
        with dpg.menu_bar():
            
            with dpg.menu(label="File"):
                dpg.add_menu_item(label="Exit", callback=dpg.stop_dearpygui)

            with dpg.menu(label="Settings"):
                dpg.add_menu_item(label="Save Settings", callback=self._save_settings_callback)
                dpg.add_menu_item(label="Save Settings As", callback = lambda: dpg.show_item(self.tag_settings_file_save))
                dpg.add_menu_item(label="Load Settings", callback=self._load_settings_callback)
                dpg.add_menu_item(label="Load Default Settings", callback=self._load_settings_callback)
                dpg.add_menu_item(label="Load Custom Settings", callback=lambda: dpg.show_item(self.tag_settings_file_load)) # Add maybe let user pick file in explorer
            
            with dpg.menu(label="Recording"):
                dpg.add_text("Recording Status:")
                if not self.test:
                    dpg.add_menu_item(label=self.bool_text_conversion(self.Recording._enabled, 'Enabled/Disabled'), tag="Menu_Recording_Item", callback=self._change_recording_callback)
                dpg.add_text("Logging Status:")
                if not self.test:
                    dpg.add_menu_item(label=self.bool_text_conversion(self.Logging.logging_enabled, 'Enabled/Disabled'), tag="Menu_Logging_Item", callback=self._change_logging_callback)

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

                 #New code - Agri

                dpg.add_menu_item(
                    label= "Test Notification",
                    callback=lambda: self.GUI_Framework.show_notification(
                        "This is my first notificaiton!"
                        ,"warning"
                    )
                )
                #add_log_event is defined within GUIbase so we don't need to reference the parent file
                dpg.add_menu_item(
                    label="Test Log Event",
                    callback=lambda: self.add_log_event( 
                        "Test log successfully created",
                        "info"
                    )
                )
                #----------------------------------------------
            with dpg.menu(label="DPG Resources"):
                dpg.add_menu_item(label="Show About", callback=lambda:dpg.show_tool(dpg.mvTool_About))
                dpg.add_menu_item(label="Show Metrics", callback=lambda:dpg.show_tool(dpg.mvTool_Metrics))
                dpg.add_menu_item(label="Show Documentation", callback=lambda:dpg.show_tool(dpg.mvTool_Doc))
                dpg.add_menu_item(label="Show Debug", callback=lambda:dpg.show_tool(dpg.mvTool_Debug))
                dpg.add_menu_item(label="Show Style Editor", callback=lambda:dpg.show_tool(dpg.mvTool_Style))
                dpg.add_menu_item(label="Show Font Manager", callback=lambda:dpg.show_tool(dpg.mvTool_Font))
                dpg.add_menu_item(label="Show Item Registry", callback=lambda:dpg.show_tool(dpg.mvTool_ItemRegistry))
                dpg.add_menu_item(label="Show Stack Tool", callback=lambda:dpg.show_tool(dpg.mvTool_Stack))

    def build_overview_measurement(self, parent : int|str):
        """
        builds the overview and measurements section in the overview tab
        """
        #---------------------------------------------------------------------------------------------------
        #   Overview Tab Measurements and Limits Section
        #---------------------------------------------------------------------------------------------------
        
        to_width = 460
        self.to_width = to_width
        to_height = self.height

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

        with dpg.child_window(pos=[self.border_size, 0], width=to_width, autosize_y=True, border=False, tag="Overview_Measurement_Window"): # posy: self.menu_bar_size + self.border_size
            to_y_pos += 10
            dpg.add_text('Measurements and Limits', pos=[to_header_x_pos, to_y_pos], tag="Measurements_and_Limits")
            dpg.bind_item_font("Measurements_and_Limits", GUI_constants.FONT_MEDIUM)
            to_y_pos += 30

            with dpg.group(pos=[0, to_y_pos]):
                with dpg.drawlist(width=to_width, height=2):
                    dpg.draw_line((to_header_x_pos, 0), (to_width-to_header_x_pos, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)
            to_y_pos += 10
            
            dpg.add_text("Filter (Measurement)", pos=[to_text_x_pos, to_y_pos])
            to_y_pos += 20
            measurement_limit_filtered_table_tag = 'Measurement_and_Limit_Table'
            dpg.add_input_text(label="Filter (inc, -exc)", pos=[to_text_x_pos, to_y_pos], user_data=measurement_limit_filtered_table_tag, callback=lambda sender, app_data, user_data: dpg.set_value(user_data, dpg.get_value(sender)))
            to_y_pos += to_y_step

            with dpg.group(pos=[to_header_x_pos, to_y_pos], width=to_width - 2*to_text_x_pos):
                
                with dpg.table(header_row=True, resizable=False, reorderable=False, policy=dpg.mvTable_SizingStretchProp,
                    borders_outerH=True, borders_innerV=False, borders_innerH=True, borders_outerV=True,
                        row_background=False, delay_search=True, tag=measurement_limit_filtered_table_tag,
                        pad_outerX=True, context_menu_in_body=True) as measurement_table:

                    col1 = dpg.add_table_column(label="Measurement")
                    with dpg.tooltip(col1):
                        dpg.add_text("Readouts of all measured values\nYou can drag any measurement to the Plot to add it")
                    
                    col2 = dpg.add_table_column(label="Value")
                    with dpg.tooltip(col2):
                        dpg.add_text("The current value of the measurement")
                    
                    col3 = dpg.add_table_column(label="Limits (Upper,\n        Lower)")
                    with dpg.tooltip(col3):
                        dpg.add_text("The limits of the measurement.\nWill change colour to yelow and red when approaching the limits")
                    
                    col4 =dpg.add_table_column(label="Limit\nEnable")
                    with dpg.tooltip(col4):
                        dpg.add_text("Enables or disables the limits")
                    
                    spacer_height = 8
                    
                    # Each connected GUI Element builds its table rows
                    for component in self.GUI_elements.values():
                        component.build_overview_table(measurement_table)

    
    def build_controller(self):
        """
        Builds the Controller Tab

        Adds the block diagram image to the background and places all the small versions of the controlers for each component in the correct places
        """
        self.control_window_width = 160

        self.ctrl_block_diagram_img_size = [1920, 1080]

        self.ctrl_block_diagram_img_width = self.width - (self.sw_width + 4*self.border_size)
        self.ctrl_block_diagram_img_height = (self.ctrl_block_diagram_img_width*self.ctrl_block_diagram_img_size[1])//self.ctrl_block_diagram_img_size[0]
        
        ctrl_x_pos = 10
        ctrl_y_pos = 30

        self.tag_tab_controller_block_diagram_child_window = "Tab_Controller_Block_Diagram_Child_Window"
        self.tag_tab_controller_block_diagram_image = "Tab_Controller_Block_Diagram_Image"

        dpg.add_text('PMR Controller', pos=[ctrl_x_pos, ctrl_y_pos], tag="Tab_Controller_Header")
        dpg.bind_item_font("Tab_Controller_Header", GUI_constants.FONT_BIG)

        ctrl_y_pos += 35
        with dpg.group(pos=[0, ctrl_y_pos]):
            with dpg.drawlist(width=210, height=2, tag="Tab_Controller_Drawlist"):
                dpg.draw_line((ctrl_x_pos, 0), (200, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE, tag="Tab_Controller_Drawline")
        ctrl_y_pos += 5

        with dpg.child_window(pos=[self.border_size, ctrl_y_pos], width=self.ctrl_block_diagram_img_width + 2*self.border_size, height=self.ctrl_block_diagram_img_height + 2*self.border_size, no_scrollbar=True, no_scroll_with_mouse=True, tag=self.tag_tab_controller_block_diagram_child_window) as control_window:
            dpg.add_image(self.tag_image_block_diagram, pos=[0, 0], height=self.ctrl_block_diagram_img_height, width=self.ctrl_block_diagram_img_width, tag=self.tag_tab_controller_block_diagram_image)

        for component in self.GUI_elements.values():
            #self.component_tab_names.update({component.name : "Tab_Individual_" + component.name})
            if component.readouts: # Check if there are readouts to display
                component.build_individual(control_window, simple=True, pos=component.pos, height=0, width=160, button_height=20, button_width=40, auto_resize_y=True, text_x_pos=5)
                
                
    def build_settings(self):
        """
        Settings tab for the adjustment of all settings related to each component, as well as global settings
        """

        x_positions = (2400, 425)

        y_offset_AIN = 1030
        y_offset_FIO = 1910

        spacing_FIO = (95, 420-95)
        spacing_AIN = 353

        LJ_names = ['AIN' + str(count) for count in range(8)] + ['FIO' + str(count) for count in range(7, -1, -1)] 

        y_offsets = [y_offset_AIN for x in range(8)] + [y_offset_FIO for x in range(8)]
        y_spacing = [spacing_AIN for x in range(8)] + [spacing_FIO[i%2] for i in range(8)]
        
        #print(y_spacing)
        

        self.LJ_image_pos_lookup : dict[str, tuple[int, int]] = {
            LJ_names[i] : (x_positions[i//8], sum(y_spacing[8*(i//8):i ]) + y_offsets[i]) for i in range(len(LJ_names))

        }
        #print(self.LJ_image_pos_lookup)

        # COM Label positions 
        spacing_COM = 498
        offset_COM = 1185
        x_pos_COM = 1700
        x_pos_labels = 2800

        self.COM_image_pos_lookup : dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
            str(i) : ((x_pos_labels, i*spacing_COM + offset_COM), (x_pos_COM, i*spacing_COM + offset_COM)) for i in range(8)
        }

        # After resize versions, start as copies of the originals
        self.LJ_image_pos_lookup_resized : dict[str, tuple[int, int]] = {key : value for key, value in self.LJ_image_pos_lookup.items()}
        self.COM_image_pos_lookup_resized : dict[str, list[tuple[int, int]]] = {key : list(value) for key, value in self.COM_image_pos_lookup.items()}


        with dpg.tab_bar(label="Settings_Tabs", reorderable=True, tag='Individual_Settings_Tabs_Bar'):
            self.component_settings_tab_names = dict()

            for component in self.GUI_elements.values():
                #print('Name of Settings being built: ', component.name)

                if component.setting_readouts: # Filters if not empty dict
                    self.component_settings_tab_names.update({component.name : "Tab_Settings_" + component.name})

                    with dpg.tab(label=" " + component.name + " ", tag=self.component_settings_tab_names[component.name]):
                        with dpg.child_window(always_auto_resize=True) as tab_window:
                            component.build_setting_readouts(tab_window, pos=(0, 0), width=400)
                            if hasattr(component, "COM_port") or component.name == "SerialCommander":
                                component.build_connections_image_tab_settings(tab_window, self.tag_image_COM_diagram, (self.height//2 * int(dpg.get_item_width(self.tag_image_COM_diagram))/int(dpg.get_item_height(self.tag_image_COM_diagram)), self.height//2), self.COM_image_pos_lookup, pos=(400, 0)) # pyright: ignore[reportArgumentType]
                            else:
                                component.build_connections_image_tab_settings(tab_window, self.tag_image_LJ_diagram, (self.height//2 * int(dpg.get_item_width(self.tag_image_LJ_diagram))/int(dpg.get_item_height(self.tag_image_LJ_diagram)), self.height//2), self.LJ_image_pos_lookup, pos=(400, 0)) # pyright: ignore[reportArgumentType]

    def build_individuals(self):
        """
        Individual tabs displaying all the information for each GUI Element individually
        """

        with dpg.tab_bar(label="Individual_Tabs", reorderable=True, tag='Individual_Tabs_Bar'):
            self.component_tab_names = dict()
            
            for component in self.GUI_elements.values():
                if component.readouts: # Filters if not empty dict
                    
                    self.component_tab_names.update({component.name : "Tab_Individual_" + component.name})

                    with dpg.tab(label=" " + component.name + " ", tag=self.component_tab_names[component.name]):
                        with dpg.child_window(autosize_x=True, autosize_y=True) as tab_window:
                            component.build_individual(tab_window, simple=False, pos=(0, 0), width=400)
                            component.build_plot_tab_individual(tab_window, pos=(400 + GUI_constants.SIZE_BORDER*2, 0))

    
    def build_tabs(self):
        """
        Builds the Tabs for each thing in the PMR Reactor
        """

        self.components = ['Atmospheric CO2', 'MAF', 'Throttle', 'Powder Delivery', 'Reactor Thermocouple', 'Reactor CO2 Meter', 'Gas Analyzer', 'Pre-HX Thermocouple', 'Post-HX Thermocouple', 'Pre-Filter Pressure', 'Post-Filter Pressure']

        self.tag_tab_overview = "Tab_Overview"
        self.tag_tab_controller = "Tab_Controller"

        # Main Tab
        with dpg.child_window(pos=[self.sw_width + self.border_size - 1, self.menu_bar_size + 3], autosize_x=True, autosize_y=True, border=True, tag="Main_Tabs"):
             #Agri code
               # Persistent critical alert banner (hidden by default).
            with dpg.child_window(
                tag="Critical_Alert_Banner",
                height=65,
                autosize_x=True,
                show=False, #hides the banner at first
                border=True
            ):
                dpg.add_text(
                    "Critical alert",
                    tag="Critical_Alert_Text",
                    color=(255, 80, 80),
                    wrap=900
                )
                #----------------------------------------------
            with dpg.tab_bar(label="Main_Tabs", reorderable=True, tag='Main_Tabs_Bar'):

                with dpg.tab(label=" Overview ", tag=self.tag_tab_overview):
                    with dpg.child_window(autosize_x=True, autosize_y=True) as tab_window:
                        self.build_overview_measurement(tab_window)
                        self.build_plot_tab_individual(tab_window, pos=(self.to_width + self.border_size, 0)) # self.tag_tab_overview
                        #component.build_plot_tab_individual(tab_window, pos=(400 + GUI_constants.SIZE_BORDER, 0))

                        #self.build_overview_measurement()
                    
                        # Build the plots that plot the measurement data
                        #with dpg.child_window(pos=[self.to_width + self.border_size, self.menu_bar_size + self.border_size], autosize_y=True, border=False, tag="Tab_Overview_Measurement_Plots_Child_Window") 
                        #self.build_plot_tab_individual(self.tag_tab_overview, pos=(self.to_width + self.border_size, self.menu_bar_size + self.border_size)) # self.tag_tab_overview
                
                with dpg.tab(label=" Controller ", tag=self.tag_tab_controller):
                    self.build_controller()

                with dpg.tab(label=" Individual Components ", tag="Tab_Individual"):
                    self.build_individuals()

                with dpg.tab(label=" Settings ", tag="Tab_Settings"):
                    self.build_settings()
                  #Agri Code
                with dpg.tab(label= " Logs", tag= "Tab_Logs"):

                    with dpg.child_window(
                        autosize_x= True, #fills the available space based on the parent window
                        autosize_y= True,
                        tag= "Logs_Window"
                    ):
                        dpg.add_text("No logs events to display",
                                     tag = "Logs_Empty_Text"
                                     )
    #Agri code

    def add_log_event(self, message: str, level: str ="info") -> None:
        # creates dictionary containing information about the log event
        event = {"time": time.strftime("%H:%M:%S"), #time display in the log window to user
                 "timestamp": time.monotonic(), #Keeps track of time so that within the GUI the message eventually disappears
                 "level": level, # severity (info, error, warning)
                 "message": message # description of the event
                 }

        #Store new event in our list of log events
        self.log_events.append(event)
        self.refresh_logs_display() #updates the log window with new event

    def refresh_logs_display(self) ->None:
        #Checks whether the Log window exsits before trying to make a change 
        if not dpg.does_item_exist("Logs_Window"):
            return
        #Delte the existing elements within Log_window (children_only)
        #Does not delete the window (parent element)
        dpg.delete_item("Logs_Window", children_only= True)

        #if there are no log events dispaly generic message in Log_Window
        if not self.log_events:
            dpg.add_text("No log events to display",
                         parent= "Logs_Window",
                        tag= "Logs_Empty_Text)"
                         )
            return
        #Loops through each stored event and makes it readable to user through string formatting 
        for event in self.log_events:

            display_event = (f"{event['time']} | "
            f"{event['level'].upper()} | "
            f"{event['message']}"

            )
        #adds the formatted events to Logs_Window (we dont want to display the dictionaries themselves)
            dpg.add_text(display_event, parent= "Logs_Window")

    def update_logs(self)-> None:
        #Get the current time
        current_time = time.monotonic()

        #Cretes a new list which only contains event whose duration is less than 5 minutes
        recent_events = []

        for event in self.log_events:
            if current_time - event["timestamp"] < 300:
                recent_events.append(event)
        #Checks whether an expired events were removed
        if len(recent_events) != len(self.log_events):
            #Replaced stored list with filtered list
            self.log_events = recent_events
            #Updates the GUI Log_Window to remove expired entries
            self.refresh_logs_display()
    def notify_user(self, message: str, level : str ="info", show_popup: bool = True)->None:

        #Record events in the gui logs tab
        self.add_log_event(message, level)

        #Display a temporary notifcaitom when requested
        if show_popup:
            self.GUI_Framework.queue_notification(message, level)

    def build(self, window) -> None:
        """
        Actually Builds the GUI
        """

        self.window = window

        # Add all the textures that need to be in the GUI
        self.create_texture_registry()

        # Set Resize callback
        dpg.set_viewport_resize_callback(self.resize_callback)

        # Build the Menu bar
        self.build_menu_bar()

        # Build the status window
        self.build_status_window()
        
        # Build the main tabs at the top of the program
        self.build_tabs()

        #Agri code - set the notify_user function to be used by the GUI_Framework and all GUI elements
        self.GUI_Framework.report_notification = self.notify_user
        for element in self.GUI_elements_extended:
            element.GUI_Framework.report_notification = self.notify_user
    
    


if __name__ == '__main__':
    
    t_start = time.time()

    #GUI_fake_element = GUIElement('test0', t_start, None, None, print, test=True)  # pyright: ignore[reportArgumentType]
    
    MAF_Sensor = MAF('MAF', 1, 0, t_start, 1, 1, print, test=True, pos=(160, 100)) # type: ignore

    Gas_Analyzer = GasAnalyzer('Gas Analyzer', 1, (7, 6, 5), t_start, 1, 1, print, test=True, pos=(735, 460)) # type: ignore

    Throttle_Controller = Throttle('Throttle', 1, 1, 7, t_start, 1, 1, 1, print, test=True, pos=(310, 10)) # type: ignore
    #Throttle_PWM = LabJackPWM('Throttle PWM', 1, 1, t_start, 1, 1, 0, 1, 1, print, test=True, pos=(350, 100))
    #Throttle_PID = PIDController('Throttle PID', t_start, 1, 1, 1, 1, 1, 1, 1, 1, print, test=True, pos=(350, 10))
    
    PD_Motor_Controller = PDMotor('PD Motor', 1, (6, 4, 5), "11001111", t_start, 1, 1, print, test=True, pos=(475, 10)) # type: ignore

    Blower_Relay = Relay('Blower Relay', 1, 3, 'Output', t_start, 1, 1, print, test=True, pos=(640, 225)) # type: ignore

    Reactor_Thermocouple = Thermocouple('Reactor TC', 1, 2, t_start, 1, 1, print, test=True, pos=(920, 262)) # type: ignore
    Pre_HX_Thermocouple = Thermocouple('Pre-HX TC', 1, 4, t_start, 1, 1, print, test=True, pos=(410, 420)) # type: ignore
    Post_HX_Thermocouple = Thermocouple('Post-HX TC', 1, 3, t_start, 1, 1, print, test=True, pos=(570, 420)) # type: ignore

    Atmospheric_CO2 = CO2Meter('Atm CO2', 'COM0', t_start, 1, 1, print, test=True, pos=(10, 10)) # type: ignore
    Reactor_CO2 = CO2Meter('Reactor CO2', 'COM1', t_start, 1, 1, print, test=True, pos=(920, 415)) # type: ignore

    Pre_Filter_Pressure = PressureSensor('Pre-F Pres', 'COM2', t_start, 1, 1, print, device_number=1, test=True, pos=(90, 450)) # type: ignore
    Post_Filter_Pressure = PressureSensor('Post-F Pres', 'COM3', t_start, 1, 1, print, device_number=2, test=True, pos=(245, 450)) # type: ignore

    GUI_Elements : list[GUIElement] = [MAF_Sensor,
                                        Gas_Analyzer,
                                        Blower_Relay,
                                        Throttle_Controller,
                                        PD_Motor_Controller,
                                        Pre_HX_Thermocouple,
                                        Post_HX_Thermocouple,
                                        Reactor_Thermocouple,
                                        Atmospheric_CO2,
                                        Reactor_CO2,
                                        Post_Filter_Pressure,
                                        Pre_Filter_Pressure]
    
    # This includes the GUI Elements which are part of other GUI Elements!
    GUI_Elements_Extended : list[GUIElement] = GUI_Elements + [Gas_Analyzer.NOX_AIN, 
                                                                Gas_Analyzer.O2_AIN,
                                                                Gas_Analyzer.CO_AIN,
                                                                Throttle_Controller.TPS,
                                                                Throttle_Controller.PWM,
                                                                PD_Motor_Controller.PWM,
                                                                PD_Motor_Controller.ENA,
                                                                PD_Motor_Controller.DIR,]

    serial_lookup : constants.Types.SerialLookupDict = {}
    LJ_lookup : constants.Types.LookupDict = {}

    for element in GUI_Elements:
        if isinstance(element, SerialDevice):
            element.serial_assign_lookup_dict(serial_lookup)

        else:
            element.LJ_assign_lookup_dict(LJ_lookup)
    
    width = 1920
    height = 1080

    dpg.setup_dearpygui()
    dpg.create_viewport(title="PMR Metal Reactor Control System", width=width, height=height, small_icon=r"assets\images\PMR_logo.ico", large_icon=r"assets\images\PMR_logo.ico")
    dpg.set_viewport_decorated(True)

    GUI_Element_Dict : dict[str, GUIElement] = {element.name : element for element in GUI_Elements}

    GUI_Test = GUIBase(GUI_Element_Dict, GUI_Elements_Extended, t_start, 1, print, window_width=width, window_height=height, test=True) # type: ignore

    with dpg.window(label="PMR Metal Reactor Control System", width=width, height=height, tag="Primary Window") as primary_window:
        GUI_Test.build(primary_window)

    dpg.set_primary_window(primary_window, True) 
    dpg.maximize_viewport()
    dpg.show_viewport()

    count = 0
    GUI_plot_readout_update_rate = 30
    plot_update_last = time.time()

    dpg.render_dearpygui_frame()

    while dpg.is_dearpygui_running():
        # Update Plots on seperate timer to increase performance
        if time.time() > (plot_update_last + 1/GUI_plot_readout_update_rate):
            for element in GUI_Elements:
                element.update_GUI(GUI_plot_readout_update_rate)

            GUI_Test.update_GUI(GUI_plot_readout_update_rate)
            plot_update_last = time.time()

        GUI_Test.update_limit_alerts()
        
        MAF_Sensor.read()
        Throttle_Controller.read()
        Pre_HX_Thermocouple.read()
        Post_HX_Thermocouple.read()
        Reactor_Thermocouple.read()
        Gas_Analyzer.read()

        if not count % 1000:
            count = 0
            #print("Serial lookup: ", serial_lookup)
            #print("LJ lookup: ", LJ_lookup)
        count += 1
        dpg.render_dearpygui_frame()
    
    dpg.destroy_context()
