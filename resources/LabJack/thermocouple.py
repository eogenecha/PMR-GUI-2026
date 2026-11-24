#---------------------------------------------------------------------------------------------------
# Thermocouple Class
# Build on LabJackAIN to add the features needed for the Thermocouple
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

# GUI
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
from resources.LabJack.AIN import LabJackAIN

from typing import Callable
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class Thermocouple(LabJackAIN):
    """
    LabJack Thermocouple Class

    This class builds on LabJackAIN to add the features needed for Thermocouples.
    For more information refer to https://support.labjack.com/docs/using-a-thermocouple-with-the-t8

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
    range : float
        The voltage range of the LabJack AIN, is set differently for better accuracy from the limited ADC range
    ef_index : int
        Specifys Type of thermocouple
    ef_config_a : int
        Specifies the Unit of Temperature Measuremnt
    ef_config_b : int
        CJC reading address
    ef_config_d : float
        CJC slope
    ef_config_e : float
        CJC Offset
    """

    def __init__(
            self,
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
            pos : tuple[int, int] = (0, 0),
            range : float = constants.Settings.IO.Thermocouple.range, # Sets the resolution of the AIN for the thermocouple for better accuracy
            ef_index : int = constants.Settings.IO.Thermocouple.ef_index, # Specifys Type of thermocouple (K Default)
            ef_config_a : int = constants.Settings.IO.Thermocouple.ef_config_a, # Specifies Reading in C
            ef_config_b : int = constants.Settings.IO.Thermocouple.ef_config_b, # CJC reading address
            ef_config_d : float = constants.Settings.IO.Thermocouple.ef_config_d, # CJC slope
            ef_config_e : float = constants.Settings.IO.Thermocouple.ef_config_e # CJC Offset
            ):       
        
        self._define_settings()
        
        self.name = name

        self._handle = LabJack_handle

        self._status = False # Start as disconnected 
        self.frames_data_not_set = 0
        self.track_status = True
        
        self.test = test
        self.bypass = bypass

        self.pos = pos
    
        # Theromocouple Setup
        self.AIN_themocouple_names = ["_RANGE", "_EF_INDEX", "_EF_CONFIG_A", "_EF_CONFIG_B", "_EF_CONFIG_D", "_EF_CONFIG_E"]

        self._range = range
        self._ef_index = ef_index
        self._ef_config_a = ef_config_a
        self._ef_config_b = ef_config_b
        self._ef_config_d = ef_config_d
        self._ef_config_e = ef_config_e

        # Analog In Setup
        self._AIN_number = int(AIN_number)
        self.get_registers_addresses(int(AIN_number))
        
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
    # AIN Number
    @property
    def AIN_number(self):
        return self._AIN_number
    
    @AIN_number.setter
    def AIN_number(self, value : int):
        old_AIN_register = self.AIN_register
        old_AIN_temp_register = self.AIN_temp_register
        
        self._AIN_number = value
        self.get_registers_addresses(value) # Update all the adresses for the AIN number change

        # Remove old register reference
        self.LJ_lookup_dict.pop(old_AIN_register, None)
        self.LJ_lookup_dict.pop(old_AIN_temp_register, None)

        # Assign new reference
        self.LJ_assign_lookup_dict(self.LJ_lookup_dict) # Update the lookup dict for the multiprocessing
        self.send_setup_command()

        # The IO process autoread still reads the old registers, swap them for the new ones or no data is set and the thermocouple shows disconnected
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_REMOVE_READ, (old_AIN_register, old_AIN_temp_register))
        self.add_read()

    @AIN_number.getter
    def AIN_number(self):
        return self._AIN_number  
    
    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN range
    @property
    def range(self):
        return self._range
    
    @range.setter
    def range(self, value : float):
        self._range = value
        self.send_setup_command()

    @range.getter
    def range(self):
        return self._range

    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN ef_index
    @property
    def ef_index(self):
        return self._ef_index
    
    @ef_index.setter
    def ef_index(self, value : int):
        self._ef_index = value
        self.send_setup_command()

    @ef_index.getter
    def ef_index(self):
        return self._ef_index

    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN ef_config_a
    @property
    def ef_config_a(self):
        return self._ef_config_a
    
    @ef_config_a.setter
    def ef_config_a(self, value : int):
        self._ef_config_a = value
        self.send_setup_command()

    @ef_config_a.getter
    def ef_config_a(self):
        return self._ef_config_a

    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN ef_config_b
    @property
    def ef_config_b(self):
        return self._ef_config_b
    
    @ef_config_b.setter
    def ef_config_b(self, value : int):
        self._ef_config_b = value
        self.send_setup_command()

    @ef_config_b.getter
    def ef_config_b(self):
        return self._ef_config_b

    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN ef_config_d
    @property
    def ef_config_d(self):
        return self._ef_config_d
    
    @ef_config_d.setter
    def ef_config_d(self, value : float):
        self._ef_config_d = value
        self.send_setup_command()

    @ef_config_d.getter
    def ef_config_d(self):
        return self._ef_config_d
    
    #-------------------------------------------------------------------------------------------------------
    # LabJack AIN ef_config_e
    @property
    def ef_config_e(self):
        return self._ef_config_e
    
    @ef_config_e.setter
    def ef_config_e(self, value : float):
        self._ef_config_e = value
        self.send_setup_command()

    @ef_config_e.getter
    def ef_config_e(self):
        return self._ef_config_e

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.Thermocouple

        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LJ Handle', 'Changes the LabJack handle (Which LabJack) the device is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number' : ('AIN Number', 'Changes the AIN Number of the device (The AIN the device is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'range' : ('LJ AIN Range', 'The voltage range of the AIN channel (For thermocouples this needs to be set low for accurate temperature readings)', 'Voltage', '[V]', 'Input Float', ('%.3f',)),
            'ef_index' : ('Thermocouple Type', 'Changes the type of thermocouple the LabJack expects (22 = Type K)', 'Type', '[TC Type]', 'Input Int', ()),
            'ef_config_a' : ('TC Temperature Unit', 'Changes the unit of temperature the LJ outputs for the thermocouple (1 = °C)', 'Unit', '[Unit]', 'Input Int', ()),
            'ef_config_b' : ('LJ CJC Reading Adress', 'The register where the CJC is located for reference temperature on the LabJack', 'Register', '[Register Number]', 'Input Int', ()),
            'ef_config_d' : ('LJ CJC Slope', 'CJC Slope, default = 1.0', 'Slope', '[V/°C]', 'Input Float', ('%.3f', )),
            'ef_config_e' : ('LJ CJC Offset', 'CJC Offset, default = 0.0', 'Voltage', '[V]', 'Input Float', ('%.3f', )),
        }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'AIN_value' : ('AIN', 'The Analog Input Voltage of the Thermocouple read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.3f',)),
            'AIN_converted' : ('Temperature', 'The Converted Temperature readout of the Thermocouple read by the LabJack', 'Temperature', '[°C]', 'Analog', ('%.1f', ))
        }

    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Temperature' :  ('AIN_converted', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }

    def get_thermocouple_registers_addresses (self):
        """
        Gets the Register Adresses for all the settings for the thermocouple
        """

        self.temperature_register_name = self.AIN_name + "_EF_READ_A"
        self.AIN_temp_register, self.AIN_temp_datatype = ljm.nameToAddress(self.temperature_register_name)

        self.AIN_themocouple_registers = []
        self.AIN_themocouple_registers_datatypes = []
        
        for i in range(len(self.AIN_themocouple_names)):
            register, datatype = ljm.nameToAddress(self.AIN_name + self.AIN_themocouple_names[i]) 
            self.AIN_themocouple_registers.append(register)
            self.AIN_themocouple_registers_datatypes.append(datatype)

    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        function_lookup = {
            self.AIN_register : (self.set, ()),
            self.AIN_temp_register : (self.set_temp, ())
        }

        LOOKUP_DICT.update(function_lookup)

        self.LJ_lookup_dict = LOOKUP_DICT 

    def get_registers_addresses (self, AIN_number : int) -> None:
        """
        Gets the Register Adresses and name for the AIN
        """
        self.AIN_name = "AIN" + str(AIN_number)

        self.AIN_register, self.AIN_datatype = ljm.nameToAddress(self.AIN_name)
        
        self.get_thermocouple_registers_addresses()

    def send_setup_command(self) -> None:
        """
        Adds the setup command for the labjack to the Pipe, so the Labjack is setup properly for the thermocouple
        """
        if self.bypass:
            ljm.eWriteAddresses(self.handle, len(self.AIN_themocouple_registers), self.AIN_themocouple_registers, self.AIN_themocouple_registers_datatypes,
                             (self.range, self.ef_index, self.ef_config_a, self.ef_config_b, self.ef_config_d, self.ef_config_e))
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_WRITE, self.handle, tuple(self.AIN_themocouple_registers), tuple(self.AIN_themocouple_registers_datatypes), (self.range, self.ef_index, self.ef_config_a, self.ef_config_b, self.ef_config_d, self.ef_config_e))

    def read(self):
        """
        Dont use this function for speed setup an autoread just for testing using add_read
        Gets the current DIO from the LabJack
        """ 
        if self.test:
            self.set(self.AIN_value + random.random() * 1/100 * random.randint(-1, 1))
            self.set_temp(self.AIN_converted + random.random() * random.randint(-1, 1))
        elif self.bypass:
            self.set(ljm.eReadName(self.handle, self.AIN_name))
            self.set_temp(ljm.eReadName(self.handle, self.temperature_register_name)) 
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, (self.AIN_register, self.AIN_temp_register), (self.AIN_datatype, self.AIN_temp_datatype))


    def add_read(self):
        """
        Adds the reads for the AIN register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.AIN_register, self.AIN_temp_register), (self.AIN_datatype, self.AIN_temp_datatype))

    def set_temp(self, updated_temp : float) -> None:
        """
        Sets the new values of the AIN based on the provided temperature
        Sets device status to True as data is being recieved and set
        """
        #if not self._status:
            #self.status = True
        
        #self.frames_data_not_set = 0

        self.AIN_converted = updated_temp
        
        ok = updated_temp != -9999 and -50 < updated_temp < 1300  # Type K plausible range
        self.update_signal_status(ok)


    def set(self, updated_value : float) -> None:
        """
        Sets the new values of the AIN based on the provided voltage
        Sets device status to True as data is being recieved and set
        """
        #if not self._status:
            #self.status = True
        
        self.frames_data_not_set = 0
        self.AIN_value = updated_value