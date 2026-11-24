#---------------------------------------------------------------------------------------------------
# GUI element
# Basic class which shows what functions all GUI elements need to have to be able to be used by the GUI
# Example: All GUI elements need a status property, so the GUI knows whether they are connected properly etc..
# How to use:
"""
# HOW TO MAKE EVERYTHING KNOWN AS A GUI ELEMENT!
class testGUIElement(GUIElement):
    def __init__(self, name, status) -> None:
        self.name = name
        self._status = status
"""
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# GUI Related
import dearpygui.dearpygui as dpg
from resources.GUI import GUI_constants
from resources.GUI.GUI_framework import GUIFramework, TagDict, AlertDict, SeriesDataDict, LookupDict, PlotDataDict, ReadoutsDict, LimitDataDict, SerialLookupDict, SeriesDataDict, HandlerLookupDict
from utilities.GUI_handler import GUIHandler

# Multiprocessing related
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging
import constants

from collections import deque
from typing import Any, Callable


class GUIElement:
    """
    GUI Element Class Initialization
    Class that is a base class for typing and function definitions universal to all GUI Elements to be compatible with the GUI.
    This class shows what attributes each GUI Element child class needs to have to be compatible

    Parameters
    ----------  
    name : str
        The name of the PID Controller, must be unique
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    limits : LimitDataDict | None
        The Limits in the form of a LimitDataDict that apply to the readouts for this class
    default_plot_len : int
        The default number of samples that are stored in the plot
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    bypass : bool
        The boolean that specifies if to bypass the IO process, but instead read from the device directly.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots  
    """
    
    def __init__(self, 
                 name : str, 
                 time_start : float, 
                 MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                 logger : ChildLogging,
                 printer : Callable,
                 limits : LimitDataDict | None = None,
                 default_plot_len : int = 6000, 
                 test : bool = False, 
                 bypass : bool = False,
                 pos : tuple[int, int] = (0, 0)
                 ) -> None:
        
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = name

        # Needs a status to tell if its working properly
        self._status = False
        # Count for number of frames the data was not set to determine if the device is connected
        self.frames_data_not_set = 0
        # Checks if we want to track the frame count, since some devices dont have a set() function so we cannot track thier status based on the frames since they set thier values
        self.track_status = True

        # Needs a test mode, so it can be run without the system connected
        self.test = test
        # Needs a bypass, so it can skip the middle process of the IO process if required
        self.bypass = bypass

        # Needs to know what position on the controller window it needs to build at
        self.pos = pos

        # Needs some readouts
        self.readout_0 = 0
        self.input_0 = 0
        self.button_0 = False

        self._define_readouts()
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'readout_0' : ('Display Name', 'Unit Descriptor', '[Display Unit]', 'Analog', ('%.1f',)),
            'input_0' : ('Display Name 1', 'Unit Descriptor1', '[Display Unit 1]', 'Drag Float', ('%.1f', 0, 100, 10)),
            'button_0' : ('Display Name 2', 'Unit Descriptor2', '[Display Unit 2]', 'Button', ('On/Off',))
        }

        
        Registered Types of readouts:
		Outputs:
			Analog: float output of any value, config: (float format,) Ex: '%.1f'
			Digital: 1 or 0 output, config: (On/Off), (Enabled/Disabled), etc.. (Text when true/text when false) None for deafult type

		Inputs:
			Button: button with only 2 options, config: (On/Off), (Enabled/Disabled), etc.. (Text when true/text when false) blank for deafult type
			Drag Float: Draggable Float or double click to enter a float, config: (float format, min value, max value, speed of drag)
			Drag Int: Draggable Int or double click to enter a int, config: (min value, max value, speed of drag)
			Combo: Select from a set of pre-determined values, config: (combo options {as a tuple of values}, default value)
			Input Text: Input any text desired, config: (hint {When no text entered has a suggestion})
			Input Int: Input any int desired, config: ()
			Input Float: Input any float desired, config: (float format)

        """

        # Needs to know which values are needed to be displayed and recorded from the GUI this is inhereted from self.readouts
        self.GUI_attribute_names = self.readouts.keys()

        # Limits optional
        if isinstance(limits, type(None)):
            self.limits : LimitDataDict = {}
            
            for attr in self.GUI_attribute_names:
                self.limits.update({attr : (False, None)})
        else:
            self.limits = limits
            
        # Needs some place to store the plot data
        self._define_plot_data()
        """
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Display Name' :  ('readout_0', 'Unit Descriptor', '[Display Unit]', deque([]), deque([])), 
                                'Display Name 1' :  ('input_0', 'Unit Descriptor1', '[Display Unit 1]', deque([]), deque([]))}
        }
        """ 

        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        #print(self.main_readouts)
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe = MultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.empty_deque = deque([], maxlen=default_plot_len)

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.GUIElement

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : ReadoutsDict = {
            'register' : ('Setting Name', 'Setting Description', 'Setting Unit Descriptor', '[Setting Unit]', 'Input Int', ()),
        }


    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'readout_0' : ('Display Name', 'Readout Description 1', 'Unit Descriptor', '[Display Unit]', 'Analog', ('%.1f',)),
            'input_0' : ('Display Name 1', 'Readout Description 2', 'Unit Descriptor1', '[Display Unit 1]', 'Drag Float', ('%.1f', 0, 100, 10)),
            'button_0' : ('Display Name 2', 'Readout Description 3', 'Unit Descriptor2', '[Display Unit 2]', 'Button', ('On/Off',))
        }

        
    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Display Name' :  ('readout_0', 'Unit Descriptor', '[Display Unit]', self.empty_deque, self.empty_deque), 
                                'Display Name 1' :  ('input_0', 'Unit Descriptor1', '[Display Unit 1]', self.empty_deque, self.empty_deque)}
        }
    
    def assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns lookup dict to main lookup dict for special commands
        Generally not used
        """

        function_lookup = {
            # For that identifier, the set function is passed so when the new value comes in at the identifier it sets it in the GUI
            #some_way_to_identify_readout_through_an_integer : (self.set, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected

    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        For LabJack this identifier is the register the value is read from etc..
        For others its from constants.Commands 
        """

        function_lookup = {
            # For that identifier, the set function is passed so when the new value comes in at the identifier it sets it in the GUI
            #some_way_to_identify_readout_through_an_integer : (self.set, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.LJ_lookup_dict = LOOKUP_DICT 


    def serial_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.SerialLookupDict):
        """
        For LabJack this identifier is the register the value is read from etc..
        For others its from constants.Commands 
        """

        function_lookup = {
            # For that identifier, the set function is passed so when the new value comes in at the identifier it sets it in the GUI
            #some_way_to_identify_readout_through_an_integer : (self.set, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.serial_lookup_dict = LOOKUP_DICT 

    @property
    def status(self):
        return self._status
    
    @status.setter
    def status(self, value : bool):
        self._status = value
        
        if self._status:
            text = "Connected"
            colour = GUI_constants.THEME_BTN_READOUT_GREEN
        else:
            text = "Disconnected"
            colour = GUI_constants.THEME_BTN_READOUT_RED
        dpg.configure_item(self.tag_sys_status_button, label=text)
        dpg.bind_item_theme(self.tag_sys_status_button, colour)

    @status.getter
    def status(self):
        return self._status

    def write(self):
        """
        This function will write the data to the target device
        If bypass is enabled it will skip input_output.py
        Otherwise it will add it to the pipe queue, for input_output.py to send it
        """ 

        if self.test:
            pass
        elif self.bypass:
            pass
            # Here you write straight to the device skipping the IO process
            # Example: ljm.eWriteName(self.handle, "DIO_EF_CLOCK{}_ENABLE".format(self.CLOCK_SOURCE), 0) # Disables clock to change clock properties
        else:
            pass
            # Now you send it as intended through the pipe for the IO process to send it to the final device
            # self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_WRITE, self.handle, tuple((self.PWM_command_registers)), tuple((self.PWM_command_datatypes)),
                                                      #(0, self.clock_divider_setting, self.clock_roll, 0, 0, self.PWM_rollover, self.CLOCK_SOURCE, 1))

        self.printer('The ', self.name, 'GUI Element does not support write()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support read()')

    def read(self):
        """
        This function will read the current value from the device
        If bypass is enabled it will immediately read from the device
        Otherwise it will add it to the pipe queue, for input_output.py to get it for you
        """
        if self.test:
            pass
        elif self.bypass:
            pass
            # Here you write straight to the device skipping the IO process
            # Example: self.value = (int(ljm.eReadName(self.handle, "DIO_STATE")) & 1<<int(self.DIO_number))>>int(self.DIO_number) # Reads Current Output state of FIO+self.DIO_NUM
        else:
            pass
            # Here you send the write through the pipe for the IO process to handle it
            # Example: self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, self.DIO_safe_register, self.DIO_safe_datatype)

        self.printer('The ', self.name, 'GUI Element does not support read()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support read()')

    def add_read(self):
        """
        Instead of having to send a read command and flooding the pipe with requests this adds the read to an autoread function in input_output.py
        so it is automatically read and sent back for you
        """ 
        
        self.printer('The ', self.name, 'GUI Element does not support add_read()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support add_read()')

        # Example: self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.DIO_safe_register,), (self.DIO_safe_datatype,))
    
    def set(self, updated_value : Any) -> None:
        """
        Sets the new values for the element from the IO process
        """

        # If the GUI Element supports set(), then it can be used to know if the GUI Element is working correctly, as when set() is called it means it is recieving data
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0

        self.printer('The ', self.name, 'GUI Element does not support set()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support set()')

        # Example: self.DIO_value = updated_value

    def check_status(self):
        """
        Checks if self.frames_data_not_set is larger than 10 frames without data update to determine if the device is connected
        """
        if self._status and self.frames_data_not_set > 10: # Check whether new data has not been recieved in 10 frames, and check if self.status is true to prevent overwriting the status over and over again, since its slower than an if boolean check
            self.status = False

    def GUI_attributes(self):
        """
        For the recording process to know which things in this class should be recorded

        returns the attributes in this class which are displayed on the GUI, used for generating the
        valid recordable attributes which can be recorded by the recording process
        """

        return (self.name, self.readouts)

    def set_value_callback(self, sender : int | str, app_data : Any, user_data : str):
        """
        Updates the values on callback from the GUI

        user_data contains the attribute name to update
        app_data contains the actual new value to update
        """
        
        attribute = user_data
        new_value = app_data

        setattr(self, attribute, new_value)
        # Add more functions here to write new value to the right location

        #self.printer('Attribute Set to: ', getattr(self, attribute, data))

    def update_status(self):
        """
        Docstring for update_status
        
        :param self: Description
        """
        if self.track_status:
            self.frames_data_not_set += 1

        self.check_status()

    def update_GUI(self, update_rate : float):
        """
        Updates the GUI for all new values recieved including plots and readouts
        """
        self.update_GUI_plots(update_rate)
        self.update_GUI_readouts()

    def update_GUI_plots(self, update_rate : float):
        """
        Updates the plots belonging to this GUI Element in the GUI
        """
        self.GUI_Framework.update_plots(update_rate)

    def update_GUI_readouts(self):
        """
        Updates the readouts belonging to this GUI Element in the GUI
        Also checks for status
        """

        self.GUI_Framework.update_readouts()
        self.GUI_Framework.update_settings()
        self.GUI_Framework.update_readout_theme()
        self.update_status()

    def build_overview_table(self, parent : str | int):
        """
        Builds an individual row in the measurement overview table
        
        Wrapper for GUI Framework function
        """

        self.GUI_Framework.build_overview_table(parent)
    
    def build_individual(self, 
            parent : int | str = dpg.last_container(),
            simple : bool = False,
            pos : tuple[int, int] = (0, 0),
            width : int = -1,
            height : int = -1,
            text_x_pos: int = 15,
            header_text_x_pos: int = 10,
            button_width: int = 100,
            button_height: int = 40,
            auto_resize_y = False
            ):
        """
        Builds the GUI for the individual tab
        
        Wrapper for GUI Framework function
        """
        
        self.GUI_Framework.build_individual_readouts(parent, simple, False, pos, width, height, text_x_pos, header_text_x_pos, button_width, button_height, auto_resize_y)

    def build_plot_tab_individual(self, parent : int | str, pos : tuple[int, int] = (0, 0), individual=True):
        """
        Builds the plots for the individual tab
        
        Wrapper for GUI Framework function
        """
        self.GUI_Framework.build_plot_tab_individual(parent, pos, individual)

    def build_setting_readouts(self, 
            parent : int | str = dpg.last_container(),
            simple : bool = False,
            pos : tuple[int, int] = (0, 0),
            width : int = -1,
            height : int = -1,
            text_x_pos : int = 15,
            header_text_x_pos : int = 10,
            button_width : int = 100,
            button_height : int = 40,
            auto_resize_y = False
            # Add more here later
            ) -> None:
        """
        Builds the GUI for the settings tab for the GUI Element

        Uses the same GUI building function as in the inidividual case
        
        Wrapper for GUI Framework function
        """
        self.GUI_Framework.build_individual_readouts(parent, simple, True, pos, width, height, text_x_pos, header_text_x_pos, button_width, button_height, auto_resize_y)
    
    def build_connections_image_tab_settings(self, parent : str | int, img : str, img_size : tuple[int, int], image_pos_dict : dict, pos : tuple[int, int] = (0, 0)) -> None:
        """
        Builds the connections image GUI for the settings tab for the GUI Element
        
        Wrapper for GUI Framework function
        """
        self.GUI_Framework.build_connections_image_tab_settings(parent, img, img_size, image_pos_dict, pos)
    
    
    def build_status(self, parent : int | str, pos : tuple[int, int], text_x_pos : int = 15, value_x_pos : int = 195, button_width : int = 75, button_height : int = 25):
        """
        Builds the status in the status window
        
        Wrapper for GUI Framework function
        """
        self.GUI_Framework.build_status(parent, pos, text_x_pos, value_x_pos, button_width, button_height)

    
    def _get_GUI_element(self, name : str) -> Any:
        """
        Only used for GUIBase to override to get GUIElements for _plot_drop()
        """
        return self

class GUIElementHandler(GUIElement):
    """
    Version of GUIElement which contains the Handler initialization as well
    """
    
    def __init__(self, 
                 name : str, 
                 time_start : float, 
                 MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                 HandlerMultiprocessingPipe : MultiprocessPiping, 
                 logger : ChildLogging,
                 printer : Callable,
                 limits : LimitDataDict | None = None,
                 default_plot_len : int = 6000, 
                 test : bool = False, 
                 bypass : bool = False,
                 pos : tuple[int, int] = (0, 0)
                 ) -> None:
        
        super().__init__(name, time_start, MultiprocessingPipe, logger, printer, limits, default_plot_len, test, bypass, pos)

        # For objects which need to use GUIHandler as well require which attributes are to be sent and which to be recieved
        self.send_attr : list[str] = []
        self.recieve_attr : list[str] = []

        self.HandlerMultiprocessingPipe = HandlerMultiprocessingPipe

        self.GUI_Handler = GUIHandler(self)