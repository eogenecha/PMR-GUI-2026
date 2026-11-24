#---------------------------------------------------------------------------------------------------
# Thermocouple_4_20mA Class
# Class to instantiate to read from the Thermocouple_4_20mA sensor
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

from typing import Callable
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class Thermocouple_4_20mA(LabJackAIN):
    """	
    LabJack Thermocouple_4_20mA Class Initialization

    This is the Thermocouple that uses the LabJack AIN and a resistor to convert from 4-20mA current 
    into a voltage reading instead of the direct thermocouple hookup.

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    AIN_number : int | str
        The AIN Number that this AIN is connected t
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

    def __init__(self, name: str, resistance : int | float, LabJack_handle: int, AIN_number: int | str, time_start: float, MultiprocessingPipe: MultiprocessPiping, logger: ChildLogging, printer: Callable, limits: LimitDataDict | None = None, default_plot_len: int = 6000, test: bool = False, bypass: bool = False, pos: tuple[int, int] = (0,0)) -> None:
        super().__init__(name, LabJack_handle, AIN_number, time_start, MultiprocessingPipe, logger, printer, limits, default_plot_len, test, bypass, pos)

        self.resistance = resistance

    def _define_readouts(self):
        """
        Defines self.readouts to replace from the AIN inhereted class
        """
        self.readouts : ReadoutsDict = {
            'AIN_value' : ('AIN', 'The Analog Input Voltage of the REOTEMP 4-20mA output Temperature Sensor read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted' : ('Temperature', 'The Converted readout of the Temperature of the REOTEMP 4-20mA output Temperature Sensor read by the LabJack', 'Temperature', '[°C]', 'Analog', ('%.1f', ))
        }
    
    def _define_plot_data(self):
        """
        Defines self.plot_data to replace from the AIN inhereted class
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Temperature' :  ('AIN_converted', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.AIN

        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LJ Handle', 'Changes the LabJack handle (Which LabJack) the device is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number' : ('AIN Number', 'Changes the AIN Number of the device (The AIN the device is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'resistance' : ('Resistance', 'Changes the Resistance used in the 4-20mA Conversion Calculation, Match this to the resistor used', 'Resistance', '[Ohm]', 'Input Float', ('%.1f',))
        }

    def calibration_formula(self, AIN : float) -> float:
        """
        Thermocouple_4_20mA specific calibration formula, converting from voltage to temperature based on datasheet and linear interpolation
        """
        return (1177 - (-18))/(20 - 4) * ((AIN/self.resistance * 1000) - 4) + (-18)  # Current to Temperature, 4mA=0F, 20mA=2150F and Linear Interpolation

    #NEW CODE - Eogene
    def signal_ok(self, voltage : float) -> bool:
        """
        NAMUR NE43: below 3.6 mA = broken wire, above 21 mA = sensor fault
        """
        current_mA = voltage / self.resistance * 1000
        return 3.6 <= current_mA <= 21.0