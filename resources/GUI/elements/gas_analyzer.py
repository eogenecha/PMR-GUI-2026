#---------------------------------------------------------------------------------------------------
# Gas Analyzer Class
# Class to instantiate to read from the Gas Analyzer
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
from resources.LabJack.AIN import LabJackAIN
from resources.GUI.elements.CO import CO
from resources.GUI.elements.O2 import O2
from resources.GUI.elements.NOX import NOX

from typing import Callable
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class GasAnalyzer(GUIElement):
    """	
    Gas Analyzer Class Initialization
    Class to instantiate to read from the Gas Analyzer, contains the O2, CO and NOX sub-classes to communicate with the specific sensors.

    Parameters
    ----------
    name : str
        The name of the component, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    AIN_numbers : tuple[int, int, int]
        The AIN Numbers referring to the AIN's of the O2, CO and NOX Sensors respectively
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

    def __init__(self, 
                 name : str,
                 LabJack_handle : int,
                 AIN_numbers : tuple[int, int, int], 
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

        self.handle = LabJack_handle

        self._status = False # Start as disconnected
        # Cannot track this device status based on the frames since it does not have a set() function
        self.track_status = False
        
        self.test = test
        self.bypass = bypass

        self.pos = pos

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

        self.O2_AIN = O2(self.name + '_O2', self.handle, AIN_numbers[0], time_start, self.MultiprocessingPipe, self.logger, self.printer, None, self.test, self.bypass)
        self.CO_AIN = CO(self.name + '_CO', self.handle, AIN_numbers[1], time_start, self.MultiprocessingPipe, self.logger, self.printer, None, self.test, self.bypass)
        self.NOX_AIN = NOX(self.name + '_NOX', self.handle, AIN_numbers[2], time_start, self.MultiprocessingPipe, self.logger, self.printer, None, self.test, self.bypass)

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

    # O2 AIN
    @property
    def AIN_value_O2(self):
        return self.O2_AIN.AIN_value
    
    @AIN_value_O2.setter
    def AIN_value_O2(self, value : float):
        self.O2_AIN.AIN_value = value

    @AIN_value_O2.getter
    def AIN_value_O2(self):
        return self.O2_AIN.AIN_value
    
    #-------------------------------------------------------------------------------------------------------
    # CO AIN
    @property
    def AIN_value_CO(self):
        return self.CO_AIN.AIN_value
    
    @AIN_value_CO.setter
    def AIN_value_CO(self, value : float):
        self.O2_AIN.AIN_value = value

    @AIN_value_CO.getter
    def AIN_value_CO(self):
        return self.CO_AIN.AIN_value
    
    #-------------------------------------------------------------------------------------------------------
    # NOX AIN    
    @property
    def AIN_value_NOX(self):
        return self.NOX_AIN.AIN_value
    
    @AIN_value_NOX.setter
    def AIN_value_NOX(self, value : float):
        self.NOX_AIN.AIN_value = value

    @AIN_value_NOX.getter
    def AIN_value_NOX(self):
        return self.NOX_AIN.AIN_value
    
    #-------------------------------------------------------------------------------------------------------
    # O2 Converted AIN
    @property
    def AIN_converted_O2(self):
        return self.O2_AIN.AIN_converted
    
    @AIN_converted_O2.setter
    def AIN_converted_O2(self, value : float):
        self.O2_AIN.AIN_converted = value

    @AIN_converted_O2.getter
    def AIN_converted_O2(self):
        return self.O2_AIN.AIN_converted
    
    #-------------------------------------------------------------------------------------------------------
    # CO Converted AIN
    @property
    def AIN_converted_CO(self):
        return self.CO_AIN.AIN_converted
    
    @AIN_converted_CO.setter
    def AIN_converted_CO(self, value : float):
        self.CO_AIN.AIN_converted = value

    @AIN_converted_CO.getter
    def AIN_converted_CO(self):
        return self.CO_AIN.AIN_converted
    
    #-------------------------------------------------------------------------------------------------------
    # NOX Converted AIN
    @property
    def AIN_converted_NOX(self):
        return self.NOX_AIN.AIN_converted
    
    @AIN_converted_NOX.setter
    def AIN_converted_NOX(self, value : float):
        self.NOX_AIN.AIN_converted = value

    @AIN_converted_NOX.getter
    def AIN_converted_NOX(self):
        return self.NOX_AIN.AIN_converted
    
    #-------------------------------------------------------------------------------------------------------
    # O2 AIN number
    @property
    def AIN_number_O2(self):
        return self.O2_AIN.AIN_number
    
    @AIN_number_O2.setter
    def AIN_number_O2(self, value : int):
        self.O2_AIN.AIN_number = value

    @AIN_number_O2.getter
    def AIN_number_O2(self):
        return self.O2_AIN.AIN_number
    
    #-------------------------------------------------------------------------------------------------------
    # CO AIN number
    @property
    def AIN_number_CO(self):
        return self.CO_AIN.AIN_number
    
    @AIN_number_CO.setter
    def AIN_number_CO(self, value : int):
        self.CO_AIN.AIN_number = value

    @AIN_number_CO.getter
    def AIN_number_CO(self):
        return self.CO_AIN.AIN_number
    
    #-------------------------------------------------------------------------------------------------------
    # NOX AIN number
    @property
    def AIN_number_NOX(self):
        return self.NOX_AIN.AIN_number
    
    @AIN_number_NOX.setter
    def AIN_number_NOX(self, value : int):
        self.NOX_AIN.AIN_number = value

    @AIN_number_NOX.getter
    def AIN_number_NOX(self):
        return self.NOX_AIN.AIN_number

    #-------------------------------------------------------------------------------------------------------
    # O2 handle
    @property
    def handle_O2(self):
        return self.O2_AIN.handle
    
    @handle_O2.setter
    def handle_O2(self, value : int):
        self.O2_AIN.handle = value

    @handle_O2.getter
    def handle_O2(self):
        return self.O2_AIN.handle
    
    #-------------------------------------------------------------------------------------------------------
    # CO AIN number
    @property
    def handle_CO(self):
        return self.CO_AIN.handle
    
    @handle_CO.setter
    def handle_CO(self, value : int):
        self.CO_AIN.handle = value

    @handle_CO.getter
    def handle_CO(self):
        return self.CO_AIN.handle
    
    #-------------------------------------------------------------------------------------------------------
    # NOX AIN number
    @property
    def handle_NOX(self):
        return self.NOX_AIN.handle
    
    @handle_NOX.setter
    def handle_NOX(self, value : int):
        self.NOX_AIN.handle = value

    @handle_NOX.getter
    def handle_NOX(self):
        return self.NOX_AIN.handle

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.GasAnalyzer

        self.setting_readouts : ReadoutsDict = {
            'handle_O2' : ('LJ Handle O2', 'Changes the LabJack handle (Which LabJack) the O2 sensor is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number_O2' : ('AIN Number O2', 'Changes the AIN Number of the O2 (The AIN the O2 is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'handle_CO' : ('LJ Handle CO', 'Changes the LabJack handle (Which LabJack) the CO sensor is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number_CO' : ('AIN Number CO', 'Changes the AIN Number of the CO (The AIN the CO is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'handle_NOX' : ('LJ Handle NOX', 'Changes the LabJack handle (Which LabJack) the NOX sensor is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number_NOX' : ('AIN Number NOX', 'Changes the AIN Number of the NOX (The AIN the NOX is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ())

        }

    def _define_readouts(self):
        """
        Defines self.readouts to replace from the GUI Element inhereted class
        """
        self.readouts : ReadoutsDict = {
            'AIN_value_O2' : ('AIN_O2', 'The Analog Input Voltage of the Oxygen Gas Sensor on the Gas Analyzer read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted_O2' : ('O2', 'The Converted readout of Oxygen Gas Concentration of the Oxygen Gas Sensor on the Gas Analyzer read by the LabJack', 'Concentration', '[%]', 'Analog', ('%.1f',)),
            'AIN_value_CO' : ('AIN_CO', 'The Analog Input Voltage of the Carbon Monoxide Sensor on the Gas Analyzer read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted_CO' : ('CO', 'The Converted readout of Carbon Monoxide Concentration of the Carbon Monoxide Sensor on the Gas Analyzer read by the LabJack', 'Concentration', '[ppm]', 'Analog', ('%.1f',)),
            'AIN_value_NOX' : ('AIN_NOX', 'The Analog Input Voltage of the Nitrous Oxides (NO2 and NO) Sensor on the Gas Analyzer read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted_NOX' : ('NOX', 'The Converted readout of Nitrous Oxides (NO2 and NO) Concentration of the Nitrous Oxides Sensor on the Gas Analyzer read by the LabJack', 'Concentration', '[ppm]', 'Analog', ('%.1f',))
        }
    
    def _define_plot_data(self):
        """
        Defines self.plot_data to replace from the AIN inhereted class
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'O2' :  ('AIN_converted_O2', 'Concentration', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'CO' :  ('AIN_converted_CO', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'NOX' :  ('AIN_converted_NOX', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        
        self.O2_AIN.LJ_assign_lookup_dict(LOOKUP_DICT)
        self.CO_AIN.LJ_assign_lookup_dict(LOOKUP_DICT)
        self.NOX_AIN.LJ_assign_lookup_dict(LOOKUP_DICT)

        self.LJ_lookup_dict = LOOKUP_DICT 

    def read(self):
        """
        Dont use this function for speed setup an autoread just for testing using add_read
        Gets the current AIN from the LabJack
        """ 
        if self.test:
            self.O2_AIN.set(self.AIN_value_O2 + random.random()*1/1000 * random.randint(-1, 1))
            self.CO_AIN.set(self.AIN_value_CO + random.random()*1/1000 * random.randint(-1, 1))
            self.NOX_AIN.set(self.AIN_value_NOX + random.random()*1/10000 * random.randint(-1, 1))
        elif self.bypass:
            self.O2_AIN.set(ljm.eReadName(self.handle, self.O2_AIN.AIN_name))
            self.CO_AIN.set(ljm.eReadName(self.handle, self.CO_AIN.AIN_name))
            self.NOX_AIN.set(ljm.eReadName(self.handle, self.NOX_AIN.AIN_name))
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, (self.O2_AIN.AIN_register, self.CO_AIN.AIN_register, self.NOX_AIN.AIN_register), (self.O2_AIN.AIN_datatype, self.CO_AIN.AIN_datatype, self.NOX_AIN.AIN_datatype))

    def add_read(self):
        """
        Adds the reads for the AIN register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.O2_AIN.AIN_register, self.CO_AIN.AIN_register, self.NOX_AIN.AIN_register), (self.O2_AIN.AIN_datatype, self.CO_AIN.AIN_datatype, self.NOX_AIN.AIN_datatype))

    def check_status(self):
        """
        Checks whether the child classes in GasAnalyzer have correct status to determine if GasAnalyzer as a whole is woirking correctly
        Overwrite of check_status in GUI Element
        """
        # Have to update the status of the children classes since they do not have update_readouts() called, since that is handled by this class instead
        
        self.O2_AIN.update_status()
        self.NOX_AIN.update_status()
        self.CO_AIN.update_status()

        if self.CO_AIN._status and self.NOX_AIN._status and self.O2_AIN._status: 
            if not self._status:  # Prevents overwrite when already True
                self.status = True
        elif self._status: # Prevents overwrite when already False
            self.status = False