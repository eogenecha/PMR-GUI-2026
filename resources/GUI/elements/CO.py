#---------------------------------------------------------------------------------------------------
# CO Class
# Class to instantiate to read from the CO sensor on the Gas Analyzer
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

class CO(LabJackAIN):
    """	
    LabJack CO Class Initialization
    Class used to read the CO Sensor on the Gas Analyzer, child class of LabJackAIN

    Parameters
    ----------
    name : str
        The name of the component, must be unique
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
    
    def _define_readouts(self):
        """
        Defines self.readouts to replace from the AIN inhereted class
        """
        self.readouts : ReadoutsDict = {
            'AIN_value' : ('CO_AIN', 'The Analog Input Voltage of the Carbon Monoxide Sensor on the Gas Analyzer read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted' : ('CO', 'The Converted readout of Carbon Monoxide Concentration of the Carbon Monoxide Sensor on the Gas Analyzer read by the LabJack', 'Concentration', '[ppm]', 'Analog', ('%.1f', ))
        }
    
    def _define_plot_data(self):
        """
        Defines self.plot_data to replace from the AIN inhereted class
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'CO' :  ('AIN_converted', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
        
    def calibration_formula(self, AIN : float) -> float:
        """
        MAF specific calibration formula
        """
        return AIN*1000 