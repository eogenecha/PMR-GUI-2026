#---------------------------------------------------------------------------------------------------
# Labjack DIO Class
# Basic class defining the framework for each specific sensor using the LabJack's Analog Input (DIO)
# features
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------
# GUI Related
import dearpygui.dearpygui as dpg

# LabJack Library
from labjack import ljm	

# Constants for the GUI
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging

import constants

from resources.GUI import GUI_constants
from resources.GUI.GUI_element import GUIElement, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework

from collections import deque

from typing import Callable

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class LabJackDIO(GUIElement):

    """	
    LabJack DIO Class Initialization
    Basic class defining the framework for each specific sensor using the LabJack's Digital Input Output (DIO)

    Parameters
    ----------
    name : str
        The name of the component, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    DIO_number : int | str
        The DIO Number that this DIO is connected to
    io_type : str
        The type of IO that this DIO is. Options include; 'Input', 'Output' and 'IO'. For if the DIO is an input only, output only or both.
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    limits : LimitDataDict | None
        The Limits in the form of a LimitDataDict that apply to the readouts for this DIO
    default_plot_len : int
        The default number of samples that are stored in the plot
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    bypass : bool
        The boolean that specifies if to bypass the IO process, but instead read from the LabJack directly.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """


    def __init__(
            self,
            name : str,
            LabJack_handle : int,
            DIO_number : int | str,
            io_type : str, 
            time_start : float, 
            MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
            logger : ChildLogging,
            printer : Callable,
            DIO_type : str = constants.Settings.IO.DIO.DIO_type,
            default_plot_len : int = 6000,
            test : bool = False,
            bypass : bool = False,
            pos : tuple[int, int] = (0, 0)
            ) -> None:       
        
        self._define_settings()

        self.name = name

        self._handle = LabJack_handle

        self._status = False # Start as disconnected
        self.frames_data_not_set = 0
        self.track_status = True
        
        self.test = test
        self.bypass = bypass

        self.pos = pos

        # DIO Setup
        self._DIO_number = int(DIO_number)
        self._DIO_type = DIO_type

        self.needs_DIO_multiread = True

        self.get_registers_addresses(self.DIO_number)
        
        self.io_type = io_type
        
        # Readouts (GUI outputs)
        self.DIO_value = constants.Settings.IO.DIO.DIO_value

        # Readouts and what to describe them as in the display GUI
        if self.io_type == 'Input':
            self.GUI_display_type = 'Digital' 
            self.set_override = False # If a input then, we want the read value to be displayed in the set function
        
        elif self.io_type == 'Output':
            self.GUI_display_type = 'Button'
            self.set_override = True # If a output then, we dont want the read value to override the set value

        elif self.io_type == 'IO':
            self.GUI_display_type = 'Button'
            self.set_override = False # If a IO then the set should not be overriden
        
        else:
            self.GUI_display_type = ''
            print("Invalid Value for io_type, only 'Input', 'Output' and 'IO' are accepted. io_type provided:  ", self.io_type)
            self.logger.log(self.logger.ERROR, "Invalid Value for io_type, only 'Input' and 'Output' are accepted. io_type provided:  ", self.io_type)

            raise Exception

        self._define_readouts()

        self.GUI_attribute_names = self.readouts.keys()

        # Limits dont exist on DIO since only 2 values so make them allways default to None limit and disabled
        self.limits : LimitDataDict = {}
        for attr in self.GUI_attribute_names:
            self.limits.update({attr : (False, None)})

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
    # DIO Number
    @property
    def DIO_number(self):
        return self._DIO_number
    
    @DIO_number.setter
    def DIO_number(self, value : int):
        old_DIO_register = self.DIO_register
        self._DIO_number = value
        self.get_registers_addresses(value) # Update all the adresses for the AIN number change

        # Remove old register reference
        del self.LJ_lookup_dict[old_DIO_register]

        self.LJ_assign_lookup_dict(self.LJ_lookup_dict) # Update the lookup dict for the multiprocessing
    @DIO_number.getter
    def DIO_number(self):
        return self._DIO_number
    
    #-------------------------------------------------------------------------------------------------------
    # DIO Type
    @property
    def DIO_type(self):
        return self._DIO_type
    
    @DIO_type.setter
    def DIO_type(self, value : str):
        old_DIO_register = self.DIO_register
        self._DIO_type = value
        self.get_registers_addresses(self.DIO_number) # Update all the adresses for the DIO type change

        # Remove old register reference
        del self.LJ_lookup_dict[old_DIO_register]

        self.LJ_assign_lookup_dict(self.LJ_lookup_dict) # Update the lookup dict for the multiprocessing

    @DIO_type.getter
    def DIO_type(self):
        return self._DIO_type

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.DIO

        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LJ Handle', 'Changes the LabJack handle (Which LabJack) the device is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number' : ('DIO Number', 'Changes the DIO Number of the device (The DIO the device is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type' : ('DIO Type', 'Changes the DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
        }
    
    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.readouts : ReadoutsDict = {
            'DIO_value' : ('DIO', 'The actual Digital Input Output State (Either on or off) of the LabJack DIO', 'State', '[HIGH/LOW]', self.GUI_display_type, ('HIGH/LOW',)),
        }
    
    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'DIO' :  ('DIO_value', 'State', '[HIGH/LOW]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns the register for the device to the LJ lookup dict, so the main program knows what device gets
        data from the register specified.
        """
        function_lookup = {
            self.DIO_register : (self.set, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.LJ_lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected


    def write(self):
        """
        This function will write the current DIO value to the LabJack
        If bypass is enabled it will immediately send it to the LabJack
        Otherwise it will add it to the pipe queue, for input_output.py to send it

        Dont use this function for speed use input_output.py just for testing
        Outputs the current DIO to the Labjack
        """ 
        if self.test:
            pass
        elif self.bypass:
            ljm.eWriteName(self.handle, self.DIO_name, self.DIO_value) 
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_WRITE, self.handle, (self.DIO_register,), (self.DIO_datatype,), (self.DIO_value,))

    def read(self):
        """
        Dont use this function for speed use input_output.py by using add_read
        Gets the current DIO from the LabJack
        """ 
        if self.test:
            self.DIO_value = random.randint(0, 1)
        elif self.bypass:
            self.DIO_value = ljm.eReadName(self.handle, self.DIO_name)  
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, self.DIO_register, self.DIO_datatype)

    def add_read(self):
        """
        Adds the reads for the DIO register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.DIO_register,), (self.DIO_datatype,))

    def set(self, updated_value : int | bool) -> None:
        """
        Sets the new values of the DIO based on the provided value
        Calls to convert the DIO and update the GUI
        Sets device status to True as data is being recieved and set
        """
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0

        if self.set_override: # Check if this is a read only type of DIO
            # If the DIO value we set is not the same one we are reading then we have to make sure to resend the right value to write
            if self.DIO_value != updated_value:
                self.write()
        else:
            # Update the value if this is a input DIO
            self.DIO_value = updated_value   

    def get_registers_addresses (self, DIO_number : int) -> None:
        """
        Gets the Register Adresses and name for the DIO
        """
        self.DIO_name = self.DIO_type + str(DIO_number)

        self.DIO_register, self.DIO_datatype = ljm.nameToAddress(self.DIO_name)