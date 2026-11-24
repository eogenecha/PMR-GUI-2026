#---------------------------------------------------------------------------------------------------
# PD Motor Class
# Class to instantiate to make the PD Motor GUI element work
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
from utilities.GUI_handler import GUIHandler

from resources.LabJack.PWM import LabJackPWM
from resources.GUI.elements.ENA import ENA
from resources.GUI.elements.DIR import DIR

from typing import Callable, Any
from collections import deque

import random
from itertools import product

#---------------------------------------------------------------------------------------------------
# Main Code
#---------------------------------------------------------------------------------------------------

class PDMotor(GUIElement):
    """	
    PD Motor Class Initialization
    Class to instantiate to read from the Powder Delivery Motor, contains the ENA, PWM and DIR sub-classes to communicate with the specific actuators in the Stepper Motor Controller.

    Parameters
    ----------
    name : str
        The name of the component, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    DIO_numbers : list[int] | tuple[int, int, int]
        The DIO Numbers referring to the DIO's of the PWM, DIR and ENA Sensors respectively
    switch_state : str
        The switch state on the Stepper Motor Controller, specifies motor current, microstep 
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
    DIO_types: list[str] | tuple[str, str, str]
        The DIO Types referring to the DIO's of the PWM, DIR and ENA Sensors respectively. Options include; 'Input', 'Output' and 'IO'. For if the DIO is an input only, output only or both.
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
                 DIO_numbers : list[int] | tuple[int, int, int], # Format [PWM, DIR, ENA]
                 switch_state : str,
                 time_start : float, 
                 MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                 logger : ChildLogging,
                 printer : Callable,
                 limits : LimitDataDict | None = None, 
                 DIO_types: list[str] | tuple[str, str, str] = [constants.Settings.IO.PDMotor.DIO_type_PWM, constants.Settings.IO.PDMotor.DIO_type_DIR, constants.Settings.IO.PDMotor.DIO_type_ENA], # Format [PWM, DIR, ENA]
                 default_plot_len : int = 6000,
                 test : bool = False, 
                 bypass : bool = False,
                 pos : tuple[int, int] = (0, 0)
                 ) -> None:

        self._define_settings()

        self.name = name

        self.handle = LabJack_handle

        self._status = False # Start as disconnected 
        self.track_status = False
        self.frames_data_not_set = 0
        
        self.test = test
        self.bypass = bypass

        self.pos = pos

        self.MAX_RPM = constants.Settings.IO.PDMotor.MAX_RPM
        self.CURRENT_MAX = constants.Settings.IO.PDMotor.CURRENT_MAX

        # (Pulse Per Revolution)
        self.PPR_LUT : dict[int, float] = constants.Settings.IO.PDMotor.PPR_LUT

        # (Peak Current, RMS Current)
        self.current_LUT : dict[int, tuple[float, float]] = constants.Settings.IO.PDMotor.current_LUT

        self._RPM = 0
        self._powder_flow = self.RPM_to_flow(self._RPM)

        self.switch_state = switch_state #"11001111"
        self.pulse_per_rev = self.PPR_get()
 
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

        self.PWM = LabJackPWM(self.name + '_PWM', self.handle, DIO_numbers[0], time_start, 20000, 50, 2, self.MultiprocessingPipe, self.logger, self.printer, limits=None, DIO_type=DIO_types[0], test=self.test, bypass=self.bypass)
        self.DIR = DIR(self.name + '_DIR', self.handle, DIO_numbers[1], 'Output', time_start, self.MultiprocessingPipe, self.logger, self.printer, DIO_type=DIO_types[1], test=self.test, bypass=self.bypass)
        self.ENA = ENA(self.name + '_ENA', self.handle, DIO_numbers[2], 'Output', time_start, self.MultiprocessingPipe, self.logger, self.printer, DIO_type=DIO_types[2], test=self.test, bypass=self.bypass)

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)
    
    #-------------------------------------------------------------------------------------------------------
    # PWM Frequency
    @property
    def frequency_PWM(self):
        return self.PWM.frequency
    
    @frequency_PWM.setter
    def frequency_PWM(self, value : float):
        self._RPM = self.PD_motor_check(self.freq_to_RPM(value))

        self.PWM.frequency = self.RPM_to_freq(self._RPM)
        self._powder_flow = self.RPM_to_flow(self._RPM)
        
        if self._RPM != 0: # Only send the update if the RPM is not 0, since 0 if invalid for PWM
            self.PWM.PWM_update()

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
    # RPM
    @property
    def RPM(self):
        return self._RPM
    
    @RPM.setter
    def RPM(self, value : float):
        self._RPM = self.PD_motor_check(value)
        self.PWM.frequency = self.RPM_to_freq(abs(value))
        self._powder_flow = self.RPM_to_flow(value)
        
        if self._RPM != 0: # Only send the update if the RPM is not 0, since 0 if invalid for PWM
            self.PWM.PWM_update()

    @RPM.getter
    def RPM(self):
        return self._RPM

    #-------------------------------------------------------------------------------------------------------
    # Powder Flow
    @property
    def powder_flow(self):
        return self._powder_flow
    
    @powder_flow.setter
    def powder_flow(self, value : float):
        self._RPM = self.PD_motor_check(self.flow_to_RPM(value))
        self._powder_flow = self.RPM_to_flow(self._RPM)
        
        self.PWM.frequency = self.RPM_to_freq(abs(self._RPM))
        if self._RPM != 0: # Only send the update if the RPM is not 0, since 0 if invalid for PWM
            self.PWM.PWM_update()

    @powder_flow.getter
    def powder_flow(self):
        return self._powder_flow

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
    # DIR DIO Value
    @property
    def DIO_value_DIR(self):
        return self.DIR.DIO_value
    
    @DIO_value_DIR.setter
    def DIO_value_DIR(self, value : float):
        self.DIR.DIO_value = value

        if self.DIO_value_DIR == 1: # If the direction is backwards
            if self._RPM > 0: # RPM is not already backwards
                self._RPM = -self._RPM # Flip RPM Sign
        elif self.DIO_value_DIR == 0: # If the direction is forwards
            if self._RPM < 0: # RPM is not already forwards
                self._RPM = -self._RPM # Flip RPM Sign 

        self.DIR.write()

    @DIO_value_DIR.getter
    def DIO_value_DIR(self):
        return self.DIR.DIO_value
    
    #-------------------------------------------------------------------------------------------------------
    # ENA DIO Value
    @property
    def DIO_value_ENA(self):
        return self.ENA.DIO_value
    
    @DIO_value_ENA.setter
    def DIO_value_ENA(self, value : float):
        self.ENA.DIO_value = value
        self.ENA.write()

    @DIO_value_ENA.getter
    def DIO_value_ENA(self):
        return self.ENA.DIO_value
    
    #-------------------------------------------------------------------------------------------------------
    # DIR AIN number
    @property
    def DIO_number_DIR(self):
        return self.DIR.DIO_number
    
    @DIO_number_DIR.setter
    def DIO_number_DIR(self, value : int):
        self.DIR.DIO_number = value

    @DIO_number_DIR.getter
    def DIO_number_DIR(self):
        return self.DIR.DIO_number
    
    #-------------------------------------------------------------------------------------------------------
    # ENA DIO number
    @property
    def DIO_number_ENA(self):
        return self.ENA.DIO_number
    
    @DIO_number_ENA.setter
    def DIO_number_ENA(self, value : int):
        self.ENA.DIO_number = value

    @DIO_number_ENA.getter
    def DIO_number_ENA(self):
        return self.ENA.DIO_number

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
    # DIR handle
    @property
    def handle_DIR(self):
        return self.DIR.handle
    
    @handle_DIR.setter
    def handle_DIR(self, value : int):
        self.DIR.handle = value

    @handle_DIR.getter
    def handle_DIR(self):
        return self.DIR.handle
    
    #-------------------------------------------------------------------------------------------------------
    # ENA handle
    @property
    def handle_ENA(self):
        return self.ENA.handle
    
    @handle_ENA.setter
    def handle_ENA(self, value : int):
        self.ENA.handle = value

    @handle_ENA.getter
    def handle_ENA(self):
        return self.ENA.handle
    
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
    # DIO Type DIR
    @property
    def DIO_type_DIR(self):
        return self.DIR.DIO_type
    
    @DIO_type_DIR.setter
    def DIO_type_DIR(self, value : str):
        self.DIR.DIO_type = value

    @DIO_type_DIR.getter
    def DIO_type_DIR(self):
        return self.DIR.DIO_type
    
    #-------------------------------------------------------------------------------------------------------
    # DIO Type ENA
    @property
    def DIO_type_ENA(self):
        return self.ENA.DIO_type
    
    @DIO_type_ENA.setter
    def DIO_type_ENA(self, value : str):
        self.ENA.DIO_type = value

    @DIO_type_ENA.getter
    def DIO_type_ENA(self):
        return self.ENA.DIO_type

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


    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.PDMotor

        self.setting_readouts : ReadoutsDict = {
            'handle_PWM' : ('LJ Handle PWM', 'Changes the PWM LabJack handle (Which LabJack) the PWM is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number_PWM' : ('DIO Number PWM', 'Changes the PWM DIO Number of the device (The DIO the PWM is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type_PWM' : ('DIO Type PWM', 'Changes the PWM DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
            'CLOCK_SOURCE_PWM' : ('Clock Source PWM', 'Changes the clock source for the PWM. Only 2 clocks are available on the LabJack 1 and 2', 'Clock', '[Clock Number]', 'Combo', (['1', '2'], '2')),
            'handle_ENA' : ('LJ Handle ENA', 'Changes the ENA LabJack handle (Which LabJack) the ENA is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number_ENA' : ('DIO Number ENA', 'Changes the ENA DIO Number of the device (The DIO the ENA is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type_ENA' : ('DIO Type ENA', 'Changes the ENA DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
            'handle_DIR' : ('LJ Handle DIR', 'Changes the DIO LabJack handle (Which LabJack) the DIO is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number_DIR' : ('DIO Number DIR', 'Changes the DIO DIO Number of the device (The DIO the DIO is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type_DIR' : ('DIO Type DIR', 'Changes the DIO DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
        }
    
    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'powder_flow' : ('Powder Flow', 'The Powder Flow amount created by the rotation of the PD Motor', 'Powder Flow', '[g/s]', 'Drag Float', ('%.1f', -self.RPM_to_flow(self.MAX_RPM), self.RPM_to_flow(self.MAX_RPM), 0.1)),
            'RPM' : ('RPM', 'The Rotations Per Minute of the Powder Delivery Motor', 'RPM', '[rpm]', 'Drag Float', ('%.1f', -self.MAX_RPM, self.MAX_RPM, 10)),
            'switch_state' : ('Switch State', 'The Switch State of the Switches on the Side of the DM542T Stepper Motor Driver, Refer to the Datasheet for more information', 'State', '[On/Off]', 'Input Text', ("11001111", )),#(tuple(([''.join(p) for p in product('10', repeat=8)])), "11001111")),
            'frequency_PWM' : ('PWM Frequency', 'The Frequency of the Pulse Width Modulation signal sent to the DM542T Stepper Motor Driver by the LabJack. This controls the PD Motor RPM', 'Frequency', '[Hz]', 'Drag Float', ('%.1f', 0.01, 100000, 10)),
            'duty_cycle_PWM' : ('PWM Duty Cycle', 'The Duty Cycle of the Pulse Width Modulation signal sent to the DM542T Stepper Motor Driver by the LabJack. This just needs to be not 0 or 100, to actually send pulses to the DM542T', 'Duty Cycle', '[%]', 'Drag Float', ('%.1f', 0, 100, 1)),
            'DIO_value_PWM' : ('PWM DIO', 'State', 'The actual Digital Input Output State (Either on or off) of the Pulse Width Modulation signal sent to the DM542T Stepper Motor Driver by the LabJack', '[Low/High]', 'Digital', ('Low/High',)),
            'DIO_value_ENA' : ('ENA', 'The Powder Delivery Motor Enable signal sent to the DM542T Stepper Motor Driver by the LabJack', 'Enable', '[Off/On]', 'Button', ('Off/On',)),
            'DIO_value_DIR' : ('DIR', 'The Powder Delivery Motor Direction signal sent to the DM542T Stepper Motor Driver by the LabJack', 'Direction', '[Back/Fore]', 'Button', ('Back/Fore',)),
        }

    
    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Powder Flow' :  ('powder_flow', 'Powder Flow', '[g/s]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'RPM' :  ('RPM', 'RPM', '[rpm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))},
            'Settings Readouts' : {'DIR' :  ('DIO_value_DIR', 'Direction', '[Backwards/Forwards]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                                   'ENA' :  ('DIO_value_ENA', 'Enable', '[Off/On]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }
    

    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict):
        
        self.PWM.LJ_assign_lookup_dict(LOOKUP_DICT)
        self.DIR.LJ_assign_lookup_dict(LOOKUP_DICT)
        self.ENA.LJ_assign_lookup_dict(LOOKUP_DICT)
        
        self.LJ_lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected


    def switch_state_update(self):
        """
        Updates the switch state of the Stepper Motor Controller
        """
        self.current_check()
        self.PWM.PWM_update() # <- may have to change for the PPR
        
    
    def current_check(self):
        """
        Ensures the current is not set higher than the max of the motor
        """
        #print(int(self.switch_state.get()[0:2], 2))
        peak_current, RMS_current = self.current_LUT[int(self.switch_state[0:2], 2)]

        if self.CURRENT_MAX < RMS_current:
            PPR = self.switch_state[-5:]

            self.switch_state = "111" + PPR

            self.GUI_Framework.popup_message("Current Draw set too High Motor Maximum is " + str(self.CURRENT_MAX) + ' resetting to 111', "PD Motor Current Excessive:")

            self.printer("Current Draw set too High Motor Maximum is ", self.CURRENT_MAX)
            self.logger.log(self.logger.ERROR, "Current Draw set too High Motor Maximum is ", self.CURRENT_MAX)

    def PPR_get(self) -> float:
        """
        Gets and converts the switch state into a pulse per revolution using the lookup table
        """
        #print(self.switch_state.get()[-4:])
        return self.PPR_LUT[int(self.switch_state[-4:], 2)]
    
    def RPM_to_freq(self, RPM : float) -> float:
        """
        Converts RPM to Frequency
        """
        return self.pulse_per_rev*(RPM/60)
        
    def freq_to_RPM(self, freq : float) -> float:
        """
        Converts Frequency to RPM
        """
        return (freq/self.pulse_per_rev)*60
    
    def RPM_to_flow(self, RPM : float) -> float:
        """
        Converts RPM to Flow [g/s] of powder
        """
        return RPM/100
        
    def flow_to_RPM(self, flow : float) -> float:
        """
        Converts Flow [g/s] of powder to RPM
        """
        return flow*100
    
    def PD_motor_check(self, RPM : float | int) -> float | int:
        """
        Checks whether the input RPM, Frequency or flow rate is within limits
        Also ensures that the PWM class only recieves positive above 0 frequencies
        Automatically calls to reverse the motor or stop it when set at 0 or negative values
        """

        # Check if exceeding the MAX RPM Limits in both directions
        if RPM > self.MAX_RPM:
            RPM = self.MAX_RPM
            self.GUI_Framework.popup_message('Max RPM for the motor is: ' + str(self.MAX_RPM) + ' RPM')
        elif self.RPM < -self.MAX_RPM:
            RPM = -self.MAX_RPM
            self.GUI_Framework.popup_message('Max RPM for the motor is: ' + str(self.MAX_RPM) + ' RPM')

        # If the RPM is negative or positive check the direction is correct
        if RPM < 0:
            if not self.DIO_value_DIR: # If the DIO value of DIR is 0 (foreward), then reverse it
                self.DIO_value_DIR = 1
            if self.DIO_value_ENA: # Check if the ENA is off, if we have RPM we want it on
                self.DIO_value_ENA = 0
        
        elif RPM > 0:
            if self.DIO_value_DIR: # If the DIO value of DIR is 1 (backwards), then reverse it
                self.DIO_value_DIR = 0
            if self.DIO_value_ENA: # Check if the ENA is off, if we have RPM we want it on
                self.DIO_value_ENA = 0
        
        elif RPM == 0:
            if not self.DIO_value_ENA: # Check if the PD motor is already off, otherwise turn it off
                self.DIO_value_ENA = 1

        return RPM

    def check_status(self):
        """
        Checks whether the child classes in PD Motor have correct status to determine if PD Motor as a whole is working correctly
        Overwrite of check_status in GUI Element
        """

        # Have to update the status of the children classes since they do not have update_readouts() called, since that is handled by this class instead
        self.PWM.update_status()
        self.DIR.update_status()
        self.ENA.update_status()

        if self.PWM._status and self.DIR._status and self.ENA._status: 
            if not self._status: # Prevents overwrite when already True
                self.status = True
        elif self._status: # Prevents overwrite when already False
            self.status = False
    
    def write(self):
        """
        Write is not supported by PD Motor, but it can be called from updates to buttons it has
        This is because it uses properties to have its child objects do the updates instead on callback
        """
        pass