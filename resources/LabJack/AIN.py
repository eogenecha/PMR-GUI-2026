#---------------------------------------------------------------------------------------------------
# Labjack AIN Class
# Basic class defining the framework for each specific sensor using the LabJack's Analog Input (AIN)
# features
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------
# GUI Related
import dearpygui.dearpygui as dpg

# LabJack Library
from labjack import ljm	

# Utilities for multiprocessing and Logging
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging

# GUI Helpers
import constants
from resources.GUI import GUI_constants
from resources.GUI.GUI_element import GUIElement, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework

from typing import Callable
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class LabJackAIN(GUIElement):

    """	
    LabJack AIN Class Initialization
    Basic class defining the framework for each specific sensor using the LabJack's Analog Input (AIN)

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    AIN_number : int | str
        The AIN Number that this AIN is connected to
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    limits : LimitDataDict | None
        The Limits in the form of a LimitDataDict that apply to the readouts for this AIN
    default_plot_len : int
        The default number of samples that are stored in the plot
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    bypass : bool
        The boolean that specifies if to bypass the IO process, but instead read from the LabJack directly.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """
    bad_reads: int = 0
    bad_reads_limit: int = 5

    def __init__(self, 
                 name : str,
                 LabJack_handle : int,
                 AIN_number : int | str, 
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
    

        self._define_settings()

        self.name = name

        self._status = False # Start as disconnected
        self.frames_data_not_set = 0
        self.track_status = True
        
        self.test = test
        self.bypass = bypass

        self.pos = pos

        # Analog In Setup (Settings)
        self._handle = LabJack_handle
        self._AIN_number = int(AIN_number)
        self.get_registers_addresses(self._AIN_number)
        

        # Readouts (GUI outputs)
        self.AIN_value = 0
        self.AIN_converted = 0

        self._define_readouts()

        self.GUI_attribute_names = self.readouts.keys()

        if isinstance(limits, type(None)):
            self.limits : LimitDataDict = {}
            
            for attr in self.GUI_attribute_names:
                self.limits.update({attr : (False, None)})
        else:
            self.limits = limits

        self.default_plot_len = default_plot_len

        self._define_plot_data()

        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe = MultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

    #-------------------------------------------------------------------------------------------------------
    # LabJack Handle
    @property
    def handle(self):
        return self._handle
    
    @handle.setter
    def handle(self, value : int):
        self._handle = value

    @handle.getter
    def handle(self):
        return self._handle

    #-------------------------------------------------------------------------------------------------------
    # AIN Number
    @property
    def AIN_number(self):
        return self._AIN_number
    
    @AIN_number.setter
    def AIN_number(self, value : int):
        old_AIN_register = self.AIN_register
        self._AIN_number = int(value)
        self.get_registers_addresses(self._AIN_number) # Update all the adresses for the AIN number change

        # Remove old register reference
        #del self.LJ_lookup_dict[old_AIN_register]
        self.LJ_lookup_dict.pop(old_AIN_register, None)

        self.LJ_assign_lookup_dict(self.LJ_lookup_dict) # Update the lookup dict for the multiprocessing

        # The IO process autoread still reads the old register, swap it for the new one or no data is set and the AIN shows disconnected
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_REMOVE_READ, (old_AIN_register,))
        self.add_read()
        
    @AIN_number.getter
    def AIN_number(self):
        return self._AIN_number

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.AIN

        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LJ Handle', 'Changes the LabJack handle (Which LabJack) the device is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number' : ('AIN Number', 'Changes the AIN Number of the device (The AIN the device is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ())
        }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'AIN_value' : ('AIN', 'The Analog Input Voltage read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted' : ('Converted', 'The Converted readout of the Analog Input Voltage read by the LabJack', 'Unknown', '[Unknown]', 'Analog', ('%.1f', ))
        }

    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Converted' :  ('AIN_converted', 'Unknown', '[Unknown]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns the register for the device to the LJ lookup dict, so the main program knows what device gets
        data from the register specified.
        """
        function_lookup = {
            self.AIN_register : (self.set, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.LJ_lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected

    def read(self):
        """
        Dont use this function for speed setup an autoread just for testing using add_read
        Gets the current AIN from the LabJack
        """ 
        if self.test:
            self.set(self.AIN_value + random.random()/10 * random.randint(-1, 1))
        elif self.bypass:
            self.set(ljm.eReadName(self.handle, self.AIN_name)) 
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, self.AIN_register, self.AIN_datatype)

    def add_read(self):
        """
        Adds the reads for the AIN register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.AIN_register,), (self.AIN_datatype,))

    def calibrate(self) -> float:
        """
        Calibrates the AIN value from a voltage to an actual reading using calibration_formula
        """
        self.AIN_converted = self.calibration_formula(self.AIN_value)
        return self.AIN_converted

    def signal_ok(self, voltage : float) -> bool:
        """
        Override this in each sensor class. Return False when the reading means the sensor wire is off.
        Default: always OK, because a plain AIN can't tell on its own.
        """
        return True

    def update_signal_status(self, ok : bool) -> None:
        """
        Shows Connected/Disconnected on the GUI based on whether the reading looks valid
        """
        self.frames_data_not_set = 0  # Data is still arriving, so the LabJack itself is fine

        if ok:
            self.bad_reads = 0
            if not self._status:
                self.status = True
        else:
            self.bad_reads += 1
            if self._status and self.bad_reads >= self.bad_reads_limit:
                self.status = False
                self.logger.log(self.logger.ERROR, self.name, ' signal lost, check the sensor wiring on ', self.AIN_name)

    def set(self, updated_value : float) -> None:
        """
        Sets the new values of the AIN based on the provided voltage
        Calls to calibrate the AIN and update the GUI
        Sets device status to True as data is being recieved and set
        """
        #if not self._status:
            #self.status = True
        #self.frames_data_not_set = 0

        self.AIN_value = updated_value
        self.calibrate()

        self.update_signal_status(self.signal_ok(updated_value))
        
    def calibration_formula(self, AIN : float) -> float:
        """
        Returns the calibrated value for the AIN voltage
        This function is overriden when defining a new sensor class to match that sensors
        calibration
        """
        return AIN 
    
    def get_registers_addresses (self, AIN_number : int) -> None:
        """
        Gets the Register Adresses and name for the AIN
        """
        self.AIN_name = "AIN" + str(AIN_number)

        self.AIN_register, self.AIN_datatype = ljm.nameToAddress(self.AIN_name)
