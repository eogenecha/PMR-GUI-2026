#---------------------------------------------------------------------------------------------------
#   serial_com_w_GUI.py is the class that allows a GUI version of SerialCommand, to change its 
#   settings from the GUI 
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
import dearpygui.dearpygui as dpg

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------
 
from resources.GUI import GUI_constants

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from resources.recording.recorder import recording_process_loop

from resources.GUI.GUI_element import GUIElement, PlotDataDict, ReadoutsDict, LimitDataDict
from resources.GUI.GUI_framework import GUIFramework

import time

import constants

from typing import Callable, Any


class SerialCommandGUI(GUIElement):
    """
    SerialCommandGUI Class Initialization
    SerialCommandGUI is the class that is a GUI version of SerialCommand, to change its settings from the GUI

    Parameters
    ----------
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """

    def __init__(self,
                time_start : float, 
                MultiprocessingPipe : MultiprocessPiping,
                logger : ChildLogging,
                printer : Callable,
                test : bool = False,
                pos : tuple[int, int] = (0, 0)
                ):
        
    
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = 'SerialCommander' # Can hard-code since only 1 instance

        self.bypass = False # Recorder does not need to bypass

        self.time_start = time_start

        # Needs a status to tell if its working properly
        self._status = True
        self.track_status = False # Dont need to track status as no set() function

        # Needs a test mode, so it can be run without the system connected
        self.test = test

        # Needs to know what position on the controller window it needs to build at
        self.pos = pos

        self._define_readouts()

        # Needs to know which values are needed to be displayed and recorded from the GUI this is inhereted from self.readouts
        self.GUI_attribute_names = self.readouts.keys()
        
        # Limits optional
        
        self.limits : LimitDataDict = {}
        
        for attr in self.GUI_attribute_names:
            self.limits.update({attr : (False, None)})

        # Needs some place to store the plot data
        self._define_plot_data()

        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        #print(self.main_readouts)
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, 6000)

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe : MultiprocessPiping = MultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.test : bool = test

        # Settings that get loaded in from the settings file, and may be changed during runtime
        self._autoread : bool = True
        self.autoread_t_last : float = 0
        self._autoread_freq : int | float = constants.Settings.IO.SerialCommand.autoread_freq

        self._serial_to_read : list[str] = []
    


    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.SerialCommand

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : ReadoutsDict = {
            'autoread' : ('Autoread', 'Enables or Disables the Autoread function on the Serial Commander', 'State', '[On/Off]', 'Button', ('On/Off',)),
            'autoread_freq' : ('Autoread Frequency', 'The frequency at which to send updates from the SerialCommander to the GUI', 'Frequency', '[Hz]', 'Input Float', ('%.1f',)),
            'serial_to_read' : ('COM Ports to Read', 'The COM Ports the SerialCommander should auto read from', 'Port', '[COM Ports]', 'Input Text', ('', )),
        }


    def _define_readouts(self):
        """
        SerialCommandGUI has no readouts
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {}

        
    def _define_plot_data(self):
        """
        SerialCommandGUI has no plots
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {}

    def assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns lookup dict for main so that main knows when the commands are recieved to run the functions below
        """

        function_lookup = {
            constants.Commands.IO.SERIAL_ADD_READ : (self.update_serial_to_read, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected

    @property
    def autoread(self):
        return self._autoread

    @autoread.setter
    def autoread(self, value : bool):
        self._autoread = value 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_AUTOREAD, value, self._autoread_freq)

    @autoread.getter
    def autoread(self):
        return self._autoread
    
    @property
    def autoread_freq(self):
        return self._autoread_freq

    @autoread_freq.setter
    def autoread_freq(self, value : float | int):
        self._autoread_freq = value 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_READ_RATE, value)

    @autoread_freq.getter
    def autoread_freq(self):
        return self._autoread_freq
    
    @property
    def serial_to_read(self):
        return self._serial_to_read

    @serial_to_read.setter
    def serial_to_read(self, text_input : str):
        try:
            COM_ports_numbers_check = tuple(int(port.strip('\'').split('COM')[-1]) for port in str(text_input).strip('[]').split(','))
            COM_ports = tuple('COM' + str(port) for port in COM_ports_numbers_check)
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_ADD_READ, COM_ports)
            self._serial_to_read = list(COM_ports)
        except:
            self.printer('Text Input for COM Ports to Read incorrect. Resetting to previous')
            self.logger.log(self.logger.ERROR, 'Text Input for COM Ports to Read incorrect. Resetting to previous')
            self.GUI_Framework.popup_message('Text Input for COM Ports to Read incorrect. Resetting to previous. Tipe: Space every COM Ports with a ", " except for the final register', 'COM Input Error:')

    @serial_to_read.getter
    def serial_to_read(self):
        return self._serial_to_read
    
    def check_status(self):
        """
        Check Status does not do anything for SerialCommandGUI as it does not connect to anything and therefore cannot be checked if it is connected
        """
        pass

    def update_serial_to_read(self, COM_ports : tuple[str, ...]):
        """
        update_serial_to_read updates the COM Ports to reflect what the IO version of SerialCommand has because each Serial Device can individually add thier own reads

        :param COM_ports: The COM Ports to set the SerialCommand Settings page to reflect from the IO SerialCommand
        :type COM_ports: tuple[str, ...]
        """
        
        self._serial_to_read = list(COM_ports) # Have to use the non-property version or it will send back to IO SerialCommand and make a loop