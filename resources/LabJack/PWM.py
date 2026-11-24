#---------------------------------------------------------------------------------------------------
# Labjack PWM Class
# Basic class defining the framework to do PWM control of any device
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------
# GUI Related
import dearpygui.dearpygui as dpg
import numpy as np

# LabJack Library
from labjack import ljm	

# Constants for the GUI
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging

import constants
from resources.GUI import GUI_constants
from resources.GUI.GUI_element import GUIElement, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework

from typing import Callable, Any
from collections import deque
import random


class LabJackPWM(GUIElement):
    """	
    LabJack PWM Class Initialization
    Basic class defining the framework to do Pulse Width Modulation control of the LabJack to any connected DIO device

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    LabJack_handle : int
        The handle that the LabJack is using
    DIO_number : int | str
            The DIO Number that this DIO is connected to
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    frequency : int | float
        The frequency or rate at which the PWM is operating at
    duty_cycle : int | float
        The duty cycle or percentage of time the PWM signal is high
    clock_source : int
        Which LabJack Clock to use the PWM feature on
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
    def __init__(
            self,
            name : str,
            LabJack_handle : int,
            DIO_number : int | str,
            time_start : float,
            frequency : int | float,
            duty_cycle : int | float,
            clock_source : int,
            MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
            logger : ChildLogging,
            printer : Callable,
            DIO_type : str = constants.Settings.IO.DIO.DIO_type,
            limits : LimitDataDict | None = None,
            default_plot_len : int = 6000,
            test : bool = False,
            bypass = False,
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

        self.needs_DIO_multiread = True

        # DIO Setup
        self._DIO_number = int(DIO_number)
        self._DIO_type = DIO_type

        self.get_registers_addresses(self.DIO_number)

        # PWM Setup
        self.CLOCK_DVISORS = constants.Settings.IO.LabJack.CLOCK_DVISORS # Valid Clock Divider settings
        self.CLOCK_SPEED = constants.Settings.IO.LabJack.CLOCK_SPEED # 100MHz Clock
        self._CLOCK_SOURCE = clock_source # Which clock to use 1 or 0
        
        # Readouts (GUI outputs)
        self.DIO_value = 0
        self.frequency = frequency
        self.duty_cycle = duty_cycle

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

        self.DIO_safe_name = "DIO_STATE" # Needed to read a DIO without changing it out of write mode
        self.DIO_safe_register, self.DIO_safe_datatype = ljm.nameToAddress("DIO_STATE") # Needed to read a DIO without changing it out of write mode

        self.get_PWM_update_command_registers()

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

    #-------------------------------------------------------------------------------------------------------
    # CLOCK SOURCE
    @property
    def CLOCK_SOURCE(self):
        return self._CLOCK_SOURCE
    
    @CLOCK_SOURCE.setter
    def CLOCK_SOURCE(self, value : str | int):
        self._CLOCK_SOURCE = int(value)

    @CLOCK_SOURCE.getter
    def CLOCK_SOURCE(self):
        return self._CLOCK_SOURCE


    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.PWM
        
        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LJ Handle', 'Changes the LabJack handle (Which LabJack) the device is connected to', 'Handle', '[Handle Number]', 'Input Int', ()),
            'DIO_number' : ('DIO Number', 'Changes the DIO Number of the device (The DIO the device is connected to the LabJack)', 'Register', '[Register Number]', 'Input Int', ()),
            'DIO_type' : ('DIO Type', 'Changes the DIO Type of the device. Options include FIO, CIO, EIO, MIO', 'Register', '[Register Type]', 'Combo', (['FIO', 'CIO', 'EIO', "MIO"], "FIO")),
            'CLOCK_SOURCE' : ('Clock Source', 'Changes the clock source for the PWM. Only 2 clocks are available on the LabJack 1 and 2', 'Clock', '[Clock Number]', 'Combo', (['1', '2'], '1')),
            
        }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            'frequency' : ('Frequency', 'The Frequency of the Pulse Width Modulation signal sent by the LabJack', 'Frequency', '[Hz]', 'Drag Float', ('%.1f', 0.01, 100000, 10)),
            'duty_cycle' : ('Duty Cycle', 'The Duty Cycle of the Pulse Width Modulation signal sent by the LabJack', 'Duty Cycle', '[%]', 'Drag Float', ('%.1f', 0, 100, 1)),
            'DIO_value' : ('DIO', 'State', 'The actual Digital Input Output State (Either on or off) of the Pulse Width Modulation signal sent by the LabJack', '[HIGH/LOW]', 'Digital', ('HIGH/LOW',))
        }

    
    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Frequency' :  ('frequency', 'Frequency', '[Hz]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'Duty Cycle' :  ('duty_cycle', 'Duty Cycle', '[%]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }

    def get_PWM_update_command_registers(self):
        """
        Gets the Register Adresses for all the PWM used registers in order to change the PWM, and gets the current values of the changing PWM variables
        """

         # Finding the registers needed to change clock settings:
        self.PWM_names = ["DIO_EF_CLOCK{}_ENABLE".format(self.CLOCK_SOURCE), # Enables / Disables Clock
                    "DIO_EF_CLOCK{}_DIVISOR".format(self.CLOCK_SOURCE), # Chenges clock divisor
                    "DIO_EF_CLOCK{}_ROLL_VALUE".format(self.CLOCK_SOURCE), # Changes clock source (1 or 2)
                    "DIO{}_EF_ENABLE".format(self.DIO_number), # Enables / Disables PWM
                    "DIO{}_EF_INDEX".format(self.DIO_number), # Specifies PWM mode for DIO
                    "DIO{}_EF_CONFIG_A".format(self.DIO_number), # Change clock rollover
                    "DIO{}_EF_OPTIONS".format(self.DIO_number) # Specify what clock to use
        ]

        self.PWM_command_order = [0, 1, 2, 0, 3, 4, 5, 6, 3]
        self.PWM_command_registers = []
        self.PWM_command_datatypes = []

        for i in self.PWM_command_order:
            register, datatype = ljm.nameToAddress(self.PWM_names[i])
            self.PWM_command_registers.append(register)
            self.PWM_command_datatypes.append(datatype)

    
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
        This function will write the current PWM settings of frequency and duty cycle to the LabJack
        If bypass is enabled it will immediately send it to the LabJack
        Otherwise it will add it to the pipe queue, for input_output.py to send it
        """ 

        if self.test:
            pass
        elif self.bypass:
            ljm.eWriteName(self.handle, "DIO_EF_CLOCK{}_ENABLE".format(self.CLOCK_SOURCE), 0) #Disables clock to change clock properties
            ljm.eWriteName(self.handle, "DIO_EF_CLOCK{}_DIVISOR".format(self.CLOCK_SOURCE), self.clock_divider_setting) # 100 MHz Core Clock / 16 = 6.25MHz
            ljm.eWriteName(self.handle, "DIO_EF_CLOCK{}_ROLL_VALUE".format(self.CLOCK_SOURCE), self.clock_roll) # Set roll to 0.625M, so repeats every 10Hz
            ljm.eWriteName(self.handle, "DIO_EF_CLOCK{}_ENABLE".format(self.CLOCK_SOURCE), 1) # Clock Re-enable
            
            ljm.eWriteName(self.handle, "DIO{}_EF_ENABLE".format(self.DIO_number), 0) # Disable before changing, 0 = Disable, 1 = Enable PWM
            ljm.eWriteName(self.handle, "DIO{}_EF_INDEX".format(self.DIO_number), 0) # 0 <- Specifies PWM mode
            ljm.eWriteName(self.handle, "DIO{}_EF_CONFIG_A".format(self.DIO_number), self.PWM_rollover) #When the specified clocks source's count matches this value
            ljm.eWriteName(self.handle, "DIO{}_EF_OPTIONS".format(self.DIO_number), self.CLOCK_SOURCE) # Bits 0-2 specify which clock source to use ... b000 for Clock0, b001 for Clock1 etc...
            ljm.eWriteName(self.handle, "DIO{}_EF_ENABLE".format(self.DIO_number), 1) #0 = Disable, 1 = Enable PWM
        else:
            

            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_WRITE, self.handle, tuple((self.PWM_command_registers)), tuple((self.PWM_command_datatypes)),
                                                      (0, self.clock_divider_setting, self.clock_roll, 1, 0, 0, self.PWM_rollover, self.CLOCK_SOURCE, 1))

    def read(self):
        """
        This function will read the current DIO value LabJack
        If bypass is enabled it will immediately send it to the LabJack
        Otherwise it will add it to the pipe queue, for input_output.py to send it 
        """
        if self.test:
            self.set(random.randint(0, 1))
        elif self.bypass:
            self.set((int(ljm.eReadName(self.handle, "DIO_STATE")) & 1<<int(self.DIO_number))>>int(self.DIO_number)) # Reads Current Output state of FIO+self.DIO_NUM
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, self.handle, self.DIO_safe_register, self.DIO_safe_datatype)

    def add_read(self):
        """
        Adds the reads for the DIO register to the LabJack autoread function in input_output.py
        """ 
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.DIO_safe_register,), (self.DIO_safe_datatype,))

    def PWM_update(self):
        """
        PWM Works by setting the freq and duty cycle of the specified DIO, so that it switches every 1/frequency seconds and stays on for duty_cycle% of the time
        PWM_Update calculates the new PWM parameters and sends it to input_output.py to be sent to the labjack
        """

        self.DC_check() # Make sure DC is within 0-100%
        self.frequency_check() # Make sure freq is above 0

        self.desired_clock_divisor = self.CLOCK_SPEED/self.frequency # Find Clock Dividor for desired freq

        self.clock_divider_setting = self.find_largest(self.CLOCK_DVISORS, self.desired_clock_divisor) # Find the biggeest one

        self.clock_roll = np.uint16((self.CLOCK_SPEED/self.clock_divider_setting)/self.frequency) # Find clock roll for the desired clock divider chosen

        self.PWM_rollover = np.uint16((self.duty_cycle/100)*self.clock_roll) # Find the Duty Cycle Roll value

        self.write()

    def find_largest(self, array, value):
        """
        Finds the largest clock out of an array to be used for the clock divisor settings in PWM_update
        """
        array = np.asarray(array)
        idx = array[(array - value) < 0].argmax()
        return array[idx]
    
    def DC_check(self):
        """
        Duty Cycle check to ensure user did not try to input a duty cycle higher or lower than 100 and 0
        """
        if self.duty_cycle > 100:
            self.printer("{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle))
            self.logger.log(self.logger.WARNING, "{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle))
            self.GUI_Framework.popup_message("{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle), "PWM Frequency Error:")

            self.duty_cycle = 100
        
        elif self.duty_cycle < 0:
            self.printer("{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle))
            self.logger.log(self.logger.WARNING, "{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle))
            self.GUI_Framework.popup_message("{}: Invalid Duty Cycle of {}, choose between 0-100%".format(self.name, self.duty_cycle), "PWM Duty Cycle Error:")

            self.duty_cycle = 0

    def frequency_check(self):
        """
        Cant have a frequency of 0 or negative in PWM, so this makes sure its not set
        """
        if self.frequency <= 0:
            self.printer("{}: Invalid Frequency of {}, frequency must be above 0, if you meant to disable the PWM then use the disable/enable button".format(self.name, self.frequency))
            self.logger.log(self.logger.WARNING, "{}: Invalid Frequency of {}, frequency must be above 0, if you meant to disable the PWM then use the disable/enable button".format(self.name, self.frequency))
            self.GUI_Framework.popup_message("{}: Invalid Frequency of {}, frequency must be above 0, if you meant to disable the PWM then use the disable/enable button".format(self.name, self.frequency), "PWM Frequency Error:")

            self.frequency = 1

    def set(self, updated_value : int | bool) -> None:
        """
        Sets the new values of the DIO based on the provided value
        Calls to convert the DIO and update the GUI
        Sets device status to True as data is being recieved and set
        """
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0

        self.DIO_value = updated_value

    def get_registers_addresses (self, DIO_number : int) -> None:
        """
        Gets the Register Adresses and name for the DIO
        """
        self.DIO_name = self.DIO_type + str(DIO_number)

        self.DIO_register, self.DIO_datatype = ljm.nameToAddress(self.DIO_name)

    