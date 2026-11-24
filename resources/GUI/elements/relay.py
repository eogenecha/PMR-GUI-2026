#---------------------------------------------------------------------------------------------------
# Relay Class
# Class to instantiate to write to the Relay self.name is used to destinguish between in the label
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
from resources.LabJack.DIO import LabJackDIO

from typing import Callable
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class Relay(LabJackDIO):
    """	
    LabJack Relay Class Initialization
    Class to instantiate to write to the Relay self.name is used to destinguish different Relays.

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
    
    def _define_readouts(self):
        """
        Defines self.readouts to replace from the DIO inhereted class
        """

        self.readouts : ReadoutsDict = {
            'DIO_value' : ('Relay', 'The Digital Input Output state of the Relay. IE if the relay is on or off represented by a 0 or 1 (Digital) signal', 'State', '[ON/OFF]', self.GUI_display_type, ('ON/OFF',)),
        }
    
    def _define_plot_data(self):
        """
        Defines self.plot_data to replace from the DIO inhereted class
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {self.name :  ('DIO_value', 'State', '[ON/OFF]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
        