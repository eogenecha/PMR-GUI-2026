#---------------------------------------------------------------------------------------------------
# LabJack Commander
# A command library for the different Labjack functions on the main process side
# This process has many functions, mainly for either sending LabJack things to inputoutput.py
# or recieving data back from input_ouput.py and updating the GUI in main
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------
from typing import Callable
Lookup_Dict = dict[int, tuple[Callable, tuple]]

from labjack import ljm	

#from resources.LabJack.AIN import LabJackAIN
#from resources.LabJack.DIO import LabJackDIO
#LabJack_Based = list[LabJackAIN | LabJackDIO]

from utilities.multiprocessing import MultiprocessPiping

from resources.GUI.GUI_element import GUIElement

import constants

#LabJack_Based = list[LabJackAIN | LabJackDIO]
#---------------------------------------------------------------------------------------------------
#   LabJack Functions
#---------------------------------------------------------------------------------------------------

class LJCommands():
    """
    A class command library for the different Labjack functions on the main process side
    This class has many functions, mainly for either sending LabJack things to inputoutput.py
    or recieving data back from input_ouput.py and updating the GUI in main
    """
    def __init__(self, LOOKUP_DICT : Lookup_Dict, MultiprocessingPipe : MultiprocessPiping) -> None:
        self.MultiprocessingPipe = MultiprocessingPipe
        
        self.lookup_assignment(LOOKUP_DICT)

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
    
    def generate_labjack_register_lookup_dict(self, LJ_GUI_Elements : list[GUIElement]) -> None:
        """
        This creates the lookup dictionary contains all the lookups for the translation of the LabJack Registers to which
        object they need to set thier values to after a read from the LabJack

        Note:
        You cannot read a LabJack DIO register without turning that register into read mode from write mode
        unless you do a bulk read of all the DIO's at once.
        Therefore this function also sends the bulk DIO reading to the right objects it knows which to send to
        because they contain a "needs_DIO_multiread" attribute
        """

        LJ_LOOKUP_DICT : Lookup_Dict = {
            ljm.nameToAddress("DIO_STATE")[0] : (self.LJ_multi_DIO_read, ())
        }

        self.DIO_update_functions : list[tuple[int, Callable]] = []
        
        for LJ_Object in LJ_GUI_Elements:
            #print(LJ_Object)
            if hasattr(LJ_Object, 'needs_DIO_multiread'):
                DIO_num = self.LJ_T8_DIO_TRANSLATION_DICT.get(LJ_Object.DIO_name) # pyright: ignore[reportAttributeAccessIssue]
                func = LJ_Object.set
                self.DIO_update_functions.append((DIO_num, func))  # pyright: ignore[reportArgumentType]

            else:
                LJ_Object.LJ_assign_lookup_dict(LJ_LOOKUP_DICT)
            
        
        self.LJ_LOOKUP_DICT = LJ_LOOKUP_DICT
        #print(self.LJ_LOOKUP_DICT.keys())
    
    def LJ_multi_DIO_read(self, updated_value : int):
        """
        This function calls every other function that needs to use the DIO multi read, and passes it the value for that DIO register
        """

        for DIO_num, function in self.DIO_update_functions:
            function((updated_value & 1<<int(DIO_num)) >> int(DIO_num))
            
    
    def lookup_assignment(self, LOOKUP_DICT : Lookup_Dict):
        """
        Assigns the functions in this module into a LOOKUP DICT, which tells the main program this is called from what functions
        this class has which it can execute, given a key from a pipe
        """
        
        function_lookup = {
            constants.Commands.IO.LJ_READ : (self.IO_LabJack_read_return_update_GUI, ()),
        }

        LOOKUP_DICT.update(function_lookup)
    
    def IO_LabJack_update_handle(self, handle : int) -> None:
        """
        Sends a command to update which handle to send the Labjack commands to (IE which device)
        """
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_HANDLE, handle)
    
    def IO_LabJack_enable_autoread(self, autoread : bool, freq : float | int | None = None) -> None:
        """
        Sends a command to enable or disable autoread
        Autoread automatically reads the LabJack at a desired frequency (IE rate of data)

        """
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_AUTOREAD, autoread, freq)

    def IO_LabJack_update_register_to_read(self, register : int | tuple, type_data : int | tuple) -> None:
        """
        Sends a command to update which registers are being red from the Labjack
        Needs to include the data_types to be read as well in type_data, use: ljm.constants.FLOAT32, ljm.constants.INT32
        """
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, register, type_data)
    
    def IO_LabJack_read(self, register : list[int] | tuple[int] | None = None, type_data : list[int] | tuple[int] | None = None) -> None:
        """
        Sends a command to update which registers are being red from the Labjack
        Needs to include the data_types to be read as well in type_data, use: ljm.constants.FLOAT32, ljm.constants.INT32
        """
        if isinstance(register, type(None)) or isinstance(type_data, type(None)):
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ)
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_READ, tuple(register), tuple(type_data))

    def IO_LabJack_read_return_update_GUI(self, registers : list | tuple, values : list | tuple) -> None:
        """
        Takes the return value from the IO_LabJack_Read returned from the input_output.py
        and writes it to the required GUI parts
        """

        for i in range(len(registers)):
            self.MultiprocessingPipe.execute_funcs([tuple((registers[i], values[i]))], self.LJ_LOOKUP_DICT) #, 

    