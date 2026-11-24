#---------------------------------------------------------------------------------------------------
#   PID.py contains a class that can be initialized to create a PID controller for any system
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
# GUI Related
import dearpygui.dearpygui as dpg

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

# GUI Helpers
import constants
from resources.GUI import GUI_constants
from resources.GUI.GUI_element import GUIElementHandler, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework
from utilities.GUI_handler import GUIHandler

import time
import random

from typing import Callable, Any
from collections import deque


class PIDController(GUIElementHandler):
    """
    PID_Controller contains all the functions needed to perform PID calculations to control a system

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    input_reading : float | int
        The current reading of the device that needs to be controlled
    setpoint : float | int
        The target reading that you wish to achieve with the PID controller
    kp : float | int
        The proportional constant
    ki : float | int
        The integral constant
    kd : float | int
        The derrivative constant
    PID_Freq : float | int
        The frequency of the PID updates in seconds (1/time of PID updates)
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the IO Process
    HandlerMultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the Calculations Process
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    limits :  tuple[int | float | None, int | float | None]
        The limits of the control_output of the PID controller see PID_limiter, (min, max)
    default_plot_len : int
        The default number of samples that are stored in the plot
    enabled :  bool
        Whether the PID Controller is enabled or not
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    bypass : bool
        The boolean that specifies if to bypass the IO process, but instead read from the LabJack directly.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """
    
    def __init__(self,
                name : str,
                time_start : float, 
                input_reading : float | int,
                setpoint : float | int,
                kp : float | int,
                ki : float | int,
                kd : float | int,
                frequency : float | int,
                MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                HandlerMultiprocessingPipe : MultiprocessPiping,
                logger : ChildLogging,
                printer : Callable,
                limits : LimitDataDict | None = None,
                default_plot_len : int = 6000,
                enabled : bool = False,
                test : bool = False,
                pos : tuple[int, int] = (0, 0)
                ) -> None:
        """
        PID_Controller contains all the functions needed to perform PID calculations to control a system

        Args:
        input_reading : The current reading of the device that needs to be controlled
        setpoint : The target reading that you wish to achieve with the PID controller
        kp : The proportional constant
        ki : The integral constant
        kd : The derrivative constant
        dt : The time between PID updates (1/Frequency of PID updates)
        limits : The limits of the control_output of the PID controller see PID_limiter, (min, max)

        Multiprocessing:
        printer : The print function to use
        logger : The logger to use

        """        
        
        self._define_settings()

        self.name = name

        # Needs a status to tell if its working properly
        self._status = True
        self.track_status = False # Dont need to track status as no set() function

        self.test = test
        self.bypass = False # No Bypass since needs calculation process

        self.pos = pos

        self.input_reading  = input_reading
        self.setpoint = setpoint 
        self.output_control = 0

        self.kp = kp  # Proportional gain
        self.ki = ki  # Integral gain
        self.kd = kd  # Derivative gain
        self.frequency = frequency  # Time step / frquency

        self.enabled = enabled

        self._define_readouts()

        self.GUI_attribute_names = self.readouts.keys()

        if isinstance(limits, type(None)):
            self.limits : LimitDataDict = {}
            
            for attr in self.GUI_attribute_names:
                self.limits.update({attr : (False, None)})
        
        self.default_plot_len = default_plot_len

        self._define_plot_data()

        self.main_readouts = [series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()] # List of readouts desired to be considered main
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe = MultiprocessingPipe
        self.HandlerMultiprocessingPipe = HandlerMultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.send_attr = ['kp', 'ki', 'kd', 'setpoint', 'frequency', 'enabled', 'input_reading']
        self.recieve_attr = ['output_control']

        self.GUI_Handler = GUIHandler(self)

        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.PID

        self.setting_readouts : ReadoutsDict = {}
    
    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'kp' : ('Proportional Gain', 'The Proportional Gain Constant used in the PID output calculation', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'ki' : ('Integral Gain', 'The Integral Gain Constant used in the PID output calculation', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'kd' : ('Derivative Gain', 'The Derivative Gain Constant used in the PID output calculation', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'frequency' : ('PID Frequency', 'The Frequency of update of the PID output calculation, IE the rate at which the PID control output is updated. Faster rate means quicker response, but more processing required', 'Frequency', '[Hz]', 'Drag Float', ('%.1f', 0.01, 60, 0.1)),
            'input_reading' : ('Input', 'The Input Reading that is used to compare to the target setpoint of the PID control in order to correct for error', 'Unit Descriptor', '[Unit]', 'Analog', ('%.1f',)),
            'setpoint' : ('Setpoint', 'The Setpoint that is used as the target for the Input Reading to match', 'Unit Descriptor', '[Unit]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'output_control' : ('Output', 'The Output of the PID calculation used to control the actuator to get the Setpoint to match the Input Reading', 'Unit Descriptor', '[Unit]', 'Analog', ('%.1f',)),
            'enabled' : ('PID On/Off', 'Wherether the PID controller is Enabled or Disabled. Only when enabled will it control the Output', 'PID State', '[On/Off]', 'Button', ('On/Off',))
        }

    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Input' :  ('input_reading', 'Unit Descriptor', '[Unit]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'Output' :  ('output_control', 'Unit Descriptor', '[Unit]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'Setpoint' :  ('setpoint', 'Unit Descriptor', '[Unit]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
    
    def write(self):
        """
        This function will write the data to the target device
        If bypass is enabled it will skip input_output.py
        Otherwise it will add it to the pipe queue, for input_output.py to send it
        """ 
        # Test and bypass dont work for PID/w/GUI since it needs to go through the calculation process
        if self.test:
            pass
        elif self.bypass:
            pass
        else:
            self.GUI_Handler.send_object_updates()
           
    def read(self):
        """
        This function will read the current value from the device
        If bypass is enabled it will immediately read from the device
        Otherwise it will add it to the pipe queue, for input_output.py to get it for you
        """

        if self.test:
            self.output_control = self.output_control + random.random() * 10 * random.randint(-1, 1)
            self.input_reading = self.input_reading + random.random() * 10 * random.randint(-1, 1)
        else:
            # The PID w\ GUI cannot read without test enabled, since it requires to go through the calculation process

            self.printer('The ', self.name, 'GUI Element does not support read()')
            self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support read()')

    def add_read(self):
        """
        Instead of having to send a read command and flooding the pipe with requests this adds the read to an autoread function in input_output.py
        so it is automatically read and sent back for you
        """ 
        # PID w GUI has no autoread function as it is automatically enabled
        
        self.printer('The ', self.name, 'GUI Element does not support add_read()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support add_read()')
    
    def set(self, updated_value : tuple[tuple[str, Any], ...]) -> None:
        """
        Sets the new values for the element for this element it is special as the format needs to be in the form as sent by the calculation process
        tuple[tuple[str, Any], ...] = tuple[tuple[attribute, new_value], ...]
        """
        self.GUI_Handler.recieve_object_updates(updated_value)

    def check_status(self):
        """
        Check Status does not do anything for PIDController as it does not connect to anything and therefore cannot be checked if it is connected
        """
        pass
    