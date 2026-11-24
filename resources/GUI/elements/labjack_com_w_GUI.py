#---------------------------------------------------------------------------------------------------
#   labjack_com_w_GUI.py is the class that allows a GUI version of LJCommand, to change its 
#   settings from the GUI 
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
import dearpygui.dearpygui as dpg
from labjack import ljm

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------
 
from resources.GUI import GUI_constants

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from resources.recording.recorder import recording_process_loop

from resources.GUI.GUI_element import GUIElement, PlotDataDict, ReadoutsDict, LimitDataDict, LookupDict
from resources.GUI.GUI_framework import GUIFramework

import time

import constants

from typing import Callable, Any


class LJCommandGUI(GUIElement):
    """
    LJCommandGUI Class Initialization
    LJCommandGUI is the class that is a GUI version of LJCommand, to change its settings from the GUI

    Parameters
    ----------
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    GUI_Elements_Extended : list[GUIElement]
        List of the Extended GUI Element Objects, used to update the handles numbers and check if the GUI Element needs DIO Multithread
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """

    def __init__(self,
                time_start : float, 
                GUI_Elements_Extended : list[GUIElement],
                MultiprocessingPipe : MultiprocessPiping,
                logger : ChildLogging,
                printer : Callable,
                test : bool = False,
                pos : tuple[int, int] = (0, 0)
                ):
        
    
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = 'LabJackCommander' # Can hard-code since only 1 instance

        self.bypass = False # Recorder does not need to bypass

        self.time_start = time_start

        # Needs a status to tell if its working properly
        self._status = True # Should always be True as this does not recieve any data from anything
        self.track_status = False # Dont need to track status as no set() function

        # Needs a test mode, so it can be run without the system connected
        self.test = test

        # Needs to know what position on the controller window it needs to build at
        self.pos = pos

        self._define_readouts()

        # Needs to know which values are needed to be displayed and recorded from the GUI this is inhereted from self.readouts
        self.GUI_attribute_names = self.readouts.keys()
        
        # Limits optional
        
        self.limits : LimitDataDict = {}
        
        for attr in self.GUI_attribute_names:
            self.limits.update({attr : (False, None)})

        # Needs some place to store the plot data
        self._define_plot_data()

        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        #print(self.main_readouts)
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, 6000)

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe : MultiprocessPiping = MultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.GUI_Elements_Extended : list[GUIElement] = GUI_Elements_Extended

        self.test : bool = test
        self._handle : int = 0 # Will be updated to real value later
        self._connection : bool = False

        # Settings that get loaded in from the settings file, and may be changed during runtime
        self._autoread : bool = False
        self.autoread_t_last : float = 0
        self._autoread_freq : int | float = constants.Settings.IO.LJCommand.autoread_freq

        # Removed settings since can cause problems with registers not initialized properly and causing crashes
        self._registers_to_read : list[int] = [] #= constants.Settings.IO.LJCommand.registers_to_read
        self.registers_to_read_datatypes : list[int] = [] #= constants.Settings.IO.LJCommand.registers_to_read_datatypes

        self.DIO_multi_read_reg, self.DIO_multi_read_datatype = ljm.nameToAddress("DIO_STATE") # Multi read register and datatype

        self.LJ_T8_DIO_TRANSLATION_DICT : dict[str, int] = {
            "FIO0" : 0,
            "FIO1" : 1,
            "FIO2" : 2,
            "FIO3" : 3,
            "FIO4" : 4,
            "FIO5" : 5,
            "FIO6" : 6,
            "FIO7" : 7,

            "EIO0" : 8,
            "EIO1" : 9,
            "EIO2" : 10,
            "EIO3" : 11,
            "EIO4" : 12,
            "EIO5" : 13,
            "EIO6" : 14,
            "EIO7" : 15,

            "CIO0" : 16,
            "CIO1" : 17,
            "CIO2" : 18,
            "CIO3" : 19
        }

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.LJCommand

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : ReadoutsDict = {
            'handle' : ('LabJack Handle', 'The handle describes which labjack the GUI is connected to', 'Handle', '[Handle]', 'Input Int', ()),
            'connection' : ('LabJack Connection', 'The connection describes if the Labjack is connected or not', 'Connection', '[Connected/Disconnected]', 'Button', ('Connected/Disconnected',)),
            'autoread' : ('Autoread', 'Enables or Disables the Autoread function on the LabJack Commander', 'State', '[On/Off]', 'Button', ('On/Off',)),
            'autoread_freq' : ('Autoread Frequency', 'The frequency at which to send updates from the LJCommander to the GUI', 'Frequency', '[Hz]', 'Input Float', ('%.1f',)),
            'registers_to_read' : ('Registers to Read', 'The registers on the LabJack for the LJCommander to read from', 'Register', '[Registers]', 'Input Text', ('', )),
        }


    def _define_readouts(self):
        """
        LJCommandGUI has no readouts
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {}

        
    def _define_plot_data(self):
        """
        LJCommandGUI has no plots
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {}

    def assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict) -> None: #LJ_GUI_Elements : list[GUIElement]
        """
        Assigns lookup dict to main lookup dict for special commands
        """
        function_lookup = {
            constants.Commands.IO.LJ_ADD_READ : (self.update_registers_to_read, ()),
            constants.Commands.IO.LJ_READ : (self.read_return_update_GUI, ()),
            constants.Commands.IO.LJ_HANDLE : (self.update_handle, ()),
            constants.Commands.IO.LJ_CONNECTED : (self.update_connected, ()),
        }

        LOOKUP_DICT.update(function_lookup)  
        
        self.lookup_dict = LOOKUP_DICT
    
    def LJ_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.LookupDict) -> None: #LJ_GUI_Elements : list[GUIElement]
        """
        This creates the lookup dictionary contains all the lookups for the translation of the LabJack Registers to which
        object they need to set thier values to after a read from the LabJack

        Note:
        You cannot read a LabJack DIO register without turning that register into read mode from write mode
        unless you do a bulk read of all the DIO's at once.
        Therefore this function also sends the bulk DIO reading to the right objects it knows which to send to
        because they contain a "needs_DIO_multiread" attribute
        """

        function_lookup = {
            self.DIO_multi_read_reg : (self.multi_DIO_read, ()),
        }

        self.DIO_update_functions : list[tuple[int, Callable]] = []
        
        for LJ_Object in self.GUI_Elements_Extended:
            #print(LJ_Object)
            if hasattr(LJ_Object, 'needs_DIO_multiread'):
                DIO_num = self.LJ_T8_DIO_TRANSLATION_DICT.get(LJ_Object.DIO_name) # pyright: ignore[reportAttributeAccessIssue]
                func = LJ_Object.set
                self.DIO_update_functions.append((DIO_num, func))  # pyright: ignore[reportArgumentType]

        LOOKUP_DICT.update(function_lookup)  
        
        self.LJ_lookup_dict = LOOKUP_DICT
        #print(self.LJ_LOOKUP_DICT.keys())

    @property
    def handle(self):
        return self._handle

    @handle.setter
    def handle(self, value : int):
        self._handle = value 
        self.update_handle(value)

    @handle.getter
    def handle(self):
        return self._handle
    
    @property
    def connection(self):
        return self._connection

    @connection.setter
    def connection(self, value : bool):
        self._connection = value
        if value:
            self.LJ_open()
        else:
            self.LJ_close()

    @connection.getter
    def connection(self):
        return self._connection

    @property
    def autoread(self):
        return self._autoread

    @autoread.setter
    def autoread(self, value : bool):
        self._autoread = value 
        self.update_autoread(value)

    @autoread.getter
    def autoread(self):
        return self._autoread
    
    @property
    def autoread_freq(self):
        return self._autoread_freq

    @autoread_freq.setter
    def autoread_freq(self, value : float | int):
        self._autoread_freq = value 
        self.update_autoread(self._autoread, value)

    @autoread_freq.getter
    def autoread_freq(self):
        return self._autoread_freq
    
    @property
    def registers_to_read(self):
        return self._registers_to_read

    @registers_to_read.setter
    def registers_to_read(self, text_input : str):
        try:
            registers = tuple(int(reg) for reg in str(text_input).strip('[]').split(', '))
            datatypes = tuple(ljm.addressToType(reg) for reg in registers)
            # Send the new registers and datatypes to IO Process, and replace them
            self.send_registers_to_read(registers, datatypes, True)
            # Update LJCommandGUI's own registers
            self.update_registers_to_read(registers, datatypes)
        except:
            self.printer('Text Input for Registers to Read incorrect. Resetting to previous')
            self.logger.log(self.logger.ERROR, 'Text Input for Registers to Read incorrect. Resetting to previous')
            self.GUI_Framework.popup_message('Text Input for Registers to Read incorrect. Resetting to previous. Tip: Space every register with a ", " except for the final register', 'LJ Register Error:')

    @registers_to_read.getter
    def registers_to_read(self):
        return self._registers_to_read
    
    def check_status(self):
        """
        Check Status does not do anything for LJCommandGUI as it does not connect to anything and therefore cannot be checked if it is connected
        """
        self.status = self._connection

    def update_registers_to_read(self, registers : tuple[int, ...], datatypes : tuple[int, ...]):
        """
        update_registers_to_read updates the read registers and datatypes to reflect what the IO version of LJCommand has because each GUI Element can individually add thier own reads

        :param registers: The registers to set the LJCommand Settings page to reflect from the IO LJCommand
        :type registers: tuple[int, ...]
        :param datatypes: The datatypes of the registers
        :type datatypes: tuple[int, ...]
        """
        
        self._registers_to_read = list(registers) # Have to use the non-property version or it will send back to IO LJCommand and make a loop
        self.registers_to_read_datatypes = list(datatypes)

    def send_registers_to_read(self, registers : tuple[int, ...], datatypes : tuple[int, ...], replace : bool = False):
        """
        send_registers_to_read sends the registers provided to LJCommand in the IO process

        :param registers: The registers to set the IO Process LJCommand to read
        :type registers: tuple[int, ...]
        :param datatypes: The datatypes of the registers
        :type datatypes: tuple[int, ...]
        """
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, registers, datatypes, replace)


    def read_return_update_GUI(self, registers : list | tuple, values : list | tuple) -> None:
        """
        Takes the return value from the IO_LabJack_Read returned from the input_output.py
        and writes it to the required GUI parts
        """

        for i in range(len(registers)):
            self.MultiprocessingPipe.execute_funcs([tuple((registers[i], values[i]))], self.LJ_lookup_dict) 

    def read(self, register : list[int] | tuple[int] | None = None, type_data : list[int] | tuple[int] | None = None) -> None:
        """
        Sends a command to update which registers are being red from the Labjack
        Needs to include the data_types to be read as well in type_data, use: ljm.constants.FLOAT32, ljm.constants.INT32
        """
        if isinstance(register, type(None)) or isinstance(type_data, type(None)):
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ)
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, tuple(register), tuple(type_data))

    def add_read(self):
        """
        add_read for LJCommandGUI adds the DIO Multi read read so it can send it out to the DIO registers which are write only
        """

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, (self.DIO_multi_read_reg,), (self.DIO_multi_read_datatype,))

    def LJ_open(self):
        """
        LJ_open sends the command to the IO process to open a LJ connection
        """

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_OPEN)
    
    def LJ_close(self):
        """
        LJ_close sends the command to the IO process to close a LJ connection at the current handle
        """
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_CLOSE, self._handle)

    def update_handle(self, handle : int) -> None:
        """
        Sends a command to update which handle to send the Labjack commands to (IE which device)
        Also updates all GUI elements on the old handle to be swapped to the new handle value
        """

        for element in self.GUI_Elements_Extended:
            if element is not self: # Remove Self References
                if hasattr(element, "handle"):
                    if getattr(element, "handle") == self._handle: # Eventually if multiple LabJacks this only swaps those already on the same LJ
                        setattr(element, "handle", handle)
        
        self._handle = handle

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_HANDLE, handle)

    #old code_Eogene
    #def update_connected(self, value : bool):
        """
        update_connected is the function to get the confirmation that the LJ is Open or  Closed from the IO Process after a LJ_open/LJ_close is called
        """

        #self._connection = value
    
    def update_connected(self, value : bool):
        """
        update_connected gets the confirmation that the LJ is Open or Closed from the IO Process.
        On a reconnect the LabJack has restarted, so resend each sensor's LabJack setup (e.g. thermocouple EF config)
        """
        was_connected = self._connection
        self._connection = value

        if value and not was_connected:
            for element in self.GUI_Elements_Extended:
                # Only AIN sensors (they have AIN_name), so motors/PWM outputs don't restart on their own
                if element is not self and hasattr(element, 'AIN_name') and hasattr(element, 'send_setup_command'):
                    element.send_setup_command()

    def update_autoread(self, autoread : bool, freq : float | int | None = None) -> None:
        """
        Sends a command to enable or disable autoread
        Autoread automatically reads the LabJack at a desired frequency (IE rate of data)

        """
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_AUTOREAD, autoread, freq)
    
    def multi_DIO_read(self, updated_value : int):
        """
        This function calls every other function that needs to use the DIO multi read, and passes it the value for that DIO register
        """
        #self.printer(updated_value)
        #self.printer(bin(int(updated_value)))

        for DIO_num, function in self.DIO_update_functions:
            function((int(updated_value) & 1<<int(DIO_num)) >> int(DIO_num))