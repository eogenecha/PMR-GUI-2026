#---------------------------------------------------------------------------------------------------
# Throttle Class
# Class to instantiate to make the Throttle GUI element work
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
from resources.GUI.GUI_element import GUIElementHandler, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework
from utilities.GUI_handler import GUIHandler

from resources.GUI.elements.TPS import TPS
from resources.LabJack.PWM import LabJackPWM
from resources.GUI.elements.PID_w_GUI import PIDController

from typing import Callable, Any
from collections import deque

import random

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class Throttle(GUIElementHandler):
    """	
    LabJack Throttle Class Initialization
    Class to instantiate to read from and Control the Throttle, contains the PWM, PID, and TPS sub-classes to communicate with the specific sensors and Actuators.

    Parameters
    ----------
    name : str
        The name of the component, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    AIN_number : int
        The AIN Number referring to the AIN of the TPS Sensor
    DIO_number : int
        The DIO Number referring to the PWM output of the LabJack
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the IO Process
    HandlerMultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the Calculations Process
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
                 AIN_number : int,
                 DIO_number : int,
                 time_start : float, 
                 MultiprocessingPipe : MultiprocessPiping, 
                 HandlerMultiprocessingPipe : MultiprocessPiping, 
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

        self.CLOCK_SOURCE = self.settings.CLOCK_SOURCE_PWM

        self._status = False # Start as disconnected
        self.frames_data_not_set = 0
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
        self.HandlerMultiprocessingPipe = HandlerMultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.PWM = LabJackPWM(self.name + '_PWM', self.handle, DIO_number, time_start, self.settings.frequency_PWM, 0, 1, self.MultiprocessingPipe, self.logger, self.printer, limits=None, test=self.test, bypass=self.bypass)
        self.PID = PIDController(self.name + '_PID', time_start, 0, self.settings.setpoint, self.settings.kp, self.settings.ki, self.settings.kd, self.settings.frequency, self.MultiprocessingPipe, self.HandlerMultiprocessingPipe, self.logger, self.printer, None, self.test, self.bypass)
        self.TPS = TPS(self.name + '_TPS', self.handle, AIN_number, time_start, self.MultiprocessingPipe, self.logger, self.printer, None, self.test, self.bypass)

        self.send_attr = ['kp', 'ki', 'kd', 'setpoint', 'frequency', 'enabled', 'input_reading']
        self.recieve_attr = ['output_control']

        self.GUI_Handler = GUIHandler(self)

        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

    #-------------------------------------------------------------------------------------------------------
    # TPS Value AIN
    @property
    def AIN_value_TPS(self):
        return self.TPS.AIN_value
    
    @AIN_value_TPS.setter
    def AIN_value_TPS(self, value : float):
        self.TPS.AIN_value = value

    @AIN_value_TPS.getter
    def AIN_value_TPS(self):
        return self.TPS.AIN_value
    
    #-------------------------------------------------------------------------------------------------------
    # TPS Converted AIN
    @property
    def AIN_converted_TPS(self):
        return self.TPS.AIN_converted
    
    @AIN_converted_TPS.setter
    def AIN_converted_TPS(self, value : float):
        self.TPS.AIN_converted = value
        self.PID.input_reading = value

    @AIN_converted_TPS.getter
    def AIN_converted_TPS(self):
        return self.TPS.AIN_converted
    
    #-------------------------------------------------------------------------------------------------------
    # TPS AIN number
    @property
    def AIN_number_TPS(self):
        return self.TPS.AIN_number
    
    @AIN_number_TPS.setter
    def AIN_number_TPS(self, value : int):
        self.TPS.AIN_number = value

    @AIN_number_TPS.getter
    def AIN_number_TPS(self):
        return self.TPS.AIN_number

    #-------------------------------------------------------------------------------------------------------
    # TPS handle
    @property
    def handle_TPS(self):
        return self.TPS.handle
    
    @handle_TPS.setter
    def handle_TPS(self, value : int):
        self.TPS.handle = value

    @handle_TPS.getter
    def handle_TPS(self):
        return self.TPS.handle

    #-------------------------------------------------------------------------------------------------------
    # PWM Frequency
    @property
    def frequency_PWM(self):
        return self.PWM.frequency
    
    @frequency_PWM.setter
    def frequency_PWM(self, value : float):
        self.PWM.frequency = value

    @frequency_PWM.getter
    def frequency_PWM(self):
        return self.PWM.frequency  

    #-------------------------------------------------------------------------------------------------------
    # PWM Duty Cycle
    @property
    def duty_cycle_PWM(self):
        return self.PWM.duty_cycle
    
    @duty_cycle_PWM.setter
    def duty_cycle_PWM(self, value : float):
        self.PWM.duty_cycle = value
        self.PWM.PWM_update()

    @duty_cycle_PWM.getter
    def duty_cycle_PWM(self):
        return self.PWM.duty_cycle  

    #-------------------------------------------------------------------------------------------------------
    # PWM DIO
    @property
    def DIO_value_PWM(self):
        return self.PWM.DIO_value
    
    @DIO_value_PWM.setter
    def DIO_value_PWM(self, value : int | bool):
        self.PWM.DIO_value = value

    @DIO_value_PWM.getter
    def DIO_value_PWM(self):
        return self.PWM.DIO_value  

    #-------------------------------------------------------------------------------------------------------
    # PWM DIO number
    @property
    def DIO_number_PWM(self):
        return self.PWM.DIO_number
    
    @DIO_number_PWM.setter
    def DIO_number_PWM(self, value : int):
        self.PWM.DIO_number = value

    @DIO_number_PWM.getter
    def DIO_number_PWM(self):
        return self.PWM.DIO_number

    #-------------------------------------------------------------------------------------------------------
    # PWM Handle
    @property
    def handle_PWM(self):
        return self.PWM.handle
    
    @handle_PWM.setter
    def handle_PWM(self, value : int):
        self.PWM.handle = value

    @handle_PWM.getter
    def handle_PWM(self):
        return self.PWM.handle
    
    #-------------------------------------------------------------------------------------------------------
    # DIO Type PWM
    @property
    def DIO_type_PWM(self):
        return self.PWM.DIO_type
    
    @DIO_type_PWM.setter
    def DIO_type_PWM(self, value : str):
        self.PWM.DIO_type = value

    @DIO_type_PWM.getter
    def DIO_type_PWM(self):
        return self.PWM.DIO_type
    
    #-------------------------------------------------------------------------------------------------------
    # CLOCK SOURCE PWM
    @property
    def CLOCK_SOURCE_PWM(self):
        return self.PWM.CLOCK_SOURCE
    
    @CLOCK_SOURCE_PWM.setter
    def CLOCK_SOURCE_PWM(self, value : int | str):
        self.PWM.CLOCK_SOURCE = int(value)

    @CLOCK_SOURCE_PWM.getter
    def CLOCK_SOURCE_PWM(self):
        return self.PWM.CLOCK_SOURCE
    
    #-------------------------------------------------------------------------------------------------------
    # PID kp
    @property
    def kp(self):
        return self.PID.kp
    
    @kp.setter
    def kp(self, value : int):
        self.PID.kp = value

    @kp.getter
    def kp(self):
        return self.PID.kp  
    
    #-------------------------------------------------------------------------------------------------------
    # PID ki
    @property
    def ki(self):
        return self.PID.ki
    
    @ki.setter
    def ki(self, value : int):
        self.PID.ki = value

    @ki.getter
    def ki(self):
        return self.PID.ki  
    
    #-------------------------------------------------------------------------------------------------------
    # PID kd
    @property
    def kd(self):
        return self.PID.kd
    
    @kd.setter
    def kd(self, value : int):
        self.PID.kd = value

    @kd.getter
    def kd_PID(self):
        return self.PID.kd 

    #-------------------------------------------------------------------------------------------------------
    # PID frequency
    @property
    def frequency(self):
        return self.PID.frequency
    
    @frequency.setter
    def frequency(self, value : float):
        self.PID.frequency = value

    @frequency.getter
    def frequency(self):
        return self.PID.frequency

    #-------------------------------------------------------------------------------------------------------
    # PID Input Reading
    @property
    def input_reading(self):
        return self.TPS.AIN_converted #self.PID.input_reading
    
    @input_reading.setter
    def input_reading(self, value : Any):
        self.printer(self.name, ': input_reading cannot be set, because it is derrived from TPS.AIN_converted')
        self.logger.log(self.logger.ERROR, self.name, ': input_reading cannot be set, because it is derrived from TPS.AIN_converted')

    @input_reading.getter
    def input_reading(self):
        return self.TPS.AIN_converted

    #-------------------------------------------------------------------------------------------------------
    # PID Setpoint
    @property
    def setpoint(self):
        return self.PID.setpoint
    
    @setpoint.setter
    def setpoint(self, value : float):
        self.PID.setpoint = value

    @setpoint.getter
    def setpoint(self):
        return self.PID.setpoint
    
    #-------------------------------------------------------------------------------------------------------
    # PID Output Control
    @property
    def output_control(self):
        return self.PID.output_control
    
    @output_control.setter
    def output_control(self, value : float):
        if self.PID.output_control != value: # Only set if different value
            self.PID.output_control = value
            
            self.PWM.duty_cycle = self.DC_check(value)
            self.PWM.PWM_update()

    @output_control.getter
    def output_control_PID(self):
        return self.PID.output_control
    
    #-------------------------------------------------------------------------------------------------------
    # PID Enable
    @property
    def enabled(self):
        return self.PID.enabled
    
    @enabled.setter
    def enabled(self, value : bool):
        self.PID.enabled = value

    @enabled.getter
    def enabled(self):
        return self.PID.enabled

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.Throttle

        self.setting_readouts : ReadoutsDict = {
            'handle_PWM' : ('LJ Handle PWM', 'Changes the PWM LabJack handle (Which LabJack) the PWM is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number_PWM' : ('DIO Number PWM', 'Changes the PWM DIO Number of the device (The DIO the PWM is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type_PWM' : ('DIO Type PWM', 'Changes the PWM DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
            'CLOCK_SOURCE_PWM' : ('Clock Source PWM', 'Changes the clock source for the PWM. Only 2 clocks are available on the LabJack 1 and 0', 'Clock', '[Clock Number]', 'Combo', (['1', '2'], '1')),
            'handle_TPS' : ('LJ Handle TPS', 'Changes the LabJack handle (Which LabJack) the TPS sensor is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'AIN_number_TPS' : ('AIN Number TPS', 'Changes the AIN Number of the TPS (The AIN the TPS is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
        }
    
    def _define_readouts(self):
        """
        Defines self.readouts to replace from the GUI Element inhereted class
        """
        self.readouts : ReadoutsDict = {
            'AIN_value_TPS' : ('AIN_TPS', 'The Analog Input Voltage of the Throttle Position Sensor on the Throttle read by the LabJack', 'Voltage', '[V]', 'Analog', ('%.1f',)),
            'AIN_converted_TPS' : ('TPS', 'The Converted readout of the Throttle Position of the Throttle Position Sensor on the Throttle read by the LabJack', 'Percent Open', '[%]', 'Analog', ('%.1f',)),

            'frequency_PWM' : ('PWM Frequency', 'The Frequency of the Pulse Width Modulation signal sent to the Throttle Motor Driver Circuit by the LabJack. 20000Hz was chosen as it is out of human audible hearing range', 'Frequency', '[Hz]', 'Drag Float', ('%.1f', 0.01, 100000, 10)),
            'duty_cycle_PWM' : ('PWM Duty Cycle', 'The Duty Cycle of the Pulse Width Modulation signal sent to the Throttle Motor Driver Circuit by the LabJack. This is what the PID controller controls to adjust the percentage open', 'Duty Cycle', '[%]', 'Drag Float', ('%.1f', 0, 100, 1)),
            'DIO_value_PWM' : ('PWM DIO', 'The actual Digital Input Output State (Either on or off) of the Pulse Width Modulation signal sent to the Throttle Motor Driver Circuit by the LabJack', 'State', '[HIGH/LOW]', 'Digital', ('HIGH/LOW',)),

            'kp' : ('Proportional Gain', 'The Proportional Gain Constant used in the PID output calculation for the Throttle', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'ki' : ('Integral Gain', 'The Integral Gain Constant used in the PID output calculation for the Throttle', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'kd' : ('Derivative Gain', 'The Derivative Gain Constant used in the PID output calculation for the Throttle', 'Gain', '[N/A]', 'Drag Float', ('%.1f', 0, 1000, 1)),
            'frequency' : ('PID Frequency', 'The Frequency of update of the PID output calculation for the Throttle, IE the rate at which the PID control output is updated. Faster rate means quicker response, but more processing required', 'Frequency', '[Hz]', 'Drag Float', ('%.1f', 0.01, 60, 0.1)),
            #'input_reading_PID' : ('TPS', 'Percent Open', '[%]', 'Analog', ('%.1f',)), -> Dont need since duplicate of AIN_converted_TPS
            'setpoint' : ('Setpoint', 'The Setpoint that is used as the target for the PID Controller to adjust the Throttle Position to match', 'Percent Open', '[%]', 'Drag Float', ('%.1f', 0, 100, 1)),
            'output_control' : ('PID Output', 'The Output of the PID calculation used to control the Throttle Pulse Width Modulatoin Duty Cycle to get the Setpoint to match the Throttle Position', 'Output', '[N/A]', 'Analog', ('%.1f',)),
            'enabled' : ('PID Enabled', 'Wherether the Throttle PID controller is Enabled or Disabled. Only when enabled will it control the Output', 'PID State', '[On/Off]', 'Button', ('On/Off',))
        }
    
    def _define_plot_data(self):
        """
        Defines self.plot_data to replace from the AIN inhereted class
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Setpoint' :  ('setpoint', 'Percent Open', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                                'TPS' :  ('AIN_converted_TPS', 'Percent Open', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))},
            'PID Readouts' : {'Setpoint' :  ('setpoint', 'Percent Open', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                                'Output' :  ('output_control', 'Output', '[N/A]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))},
            'PWM Readouts' : {'Duty Cycle' :  ('duty_cycle_PWM', 'Duty Cycle', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))},        
        }
    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        
        self.PWM.LJ_assign_lookup_dict(LOOKUP_DICT)
        self.TPS.LJ_assign_lookup_dict(LOOKUP_DICT)
        
        self.LJ_lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected


    def read(self):
        """
        Dont use this function for speed setup an autoread just for testing using add_read
        Gets the current AIN from the LabJack
        """ 
        if self.test:
            self.TPS.set(self.AIN_value_TPS + random.random() * random.randint(-1, 1))
            self.output_control = self.output_control_PID + random.random() * 10 * random.randint(-1, 1)
        elif self.bypass:
            self.TPS.set(ljm.eReadName(self.handle, self.TPS.AIN_name))
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, (self.TPS.AIN_register,), (self.TPS.AIN_datatype,))
    
    def add_read(self):
        """
        Adds the reads for the AIN register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.TPS.AIN_register,), (self.TPS.AIN_datatype,))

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

    
    def set(self, updated_value : tuple[tuple[str, Any], ...]) -> None:
        """
        Sets the new values for the element for this element it is special as the format needs to be in the form as sent by the calculation process
        tuple[tuple[str, Any], ...] = tuple[tuple[attribute, new_value], ...]
        Sets device status to True as data is being recieved and set
        """
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0
        
        self.GUI_Handler.recieve_object_updates(updated_value)
    
    def check_status(self):
        """
        Checks whether the child classes in Throttle have correct status to determine if Throttle as a whole is working correctly
        Overwrite of check_status in GUI Element
        """
        # Have to update the status of the children classes since they do not have update_readouts() called, since that is handled by this class instead
        self.PWM.update_status()
        self.TPS.update_status()
        self.PID.update_status()
        
        if self.PWM._status and self.TPS._status and self.PID._status: 
            if not self._status: # Prevents overwrite when already True
                self.status = True
        elif self._status: # Prevents overwrite when already False
            self.status = False    

    def DC_check(self, duty_cycle : float | int) -> float | int:
        """
        Duty Cycle check to cap the duty cycle sent to the PWM to the limits
        """
        if duty_cycle > 100:
            return 100
        
        elif duty_cycle < 0:
            return 0
        else:
            return duty_cycle         