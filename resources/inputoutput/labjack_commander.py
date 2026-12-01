#---------------------------------------------------------------------------------------------------
#   labjack_commander.py contains all the functions for reading from the labjack and sending the
#   results to the GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from labjack import ljm

import traceback
from typing import Callable

import random
import time
#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------
import logging
from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from resources.GUI.GUI_helper import GUIHelper

import constants

class LJCommand(GUIHelper):
    """
    LJCommand Class Initialization
    LJCommander contains all the functions needed to translate the sent command functions in LOOKUP DICT,
    and call the correct functions to send back updated values as a result of a read/write to the LabJack

    Parameters
    ----------
    LOOKUP_DICT : constants.Types.LookupDict
        The lookup dict to use to add this clsses functions to
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    """
        
    def __init__(self, LOOKUP_DICT : constants.Types.LookupDict, MultiprocessingPipe : MultiprocessPiping, logger : ChildLogging , printer : Callable, test : bool = False):
        # Attributes that can be different than the settings every time, but lilely not changed in runtime
        self.name = 'LJ Commander' # Only one instace of this, so name can be hard-
        
        self._define_settings()

        self.LJ_open = True

        self.handle : int # Not initialized untill Open is called
        self.test : bool = test
        self.connection : bool = False

        # Live disconnect detection: how often (s) to ping the LabJack
        self.heartbeat_period : float = 1.0
        self.heartbeat_t_last : float = 0

        # Settings that get loaded in from the settings file, and may be changed during runtime
        self.autoread : bool = False
        self.autoread_t_last : float = 0
        self.autoread_freq : int | float = constants.Settings.IO.LJCommand.autoread_freq

        # Removed settings since can cause problems with registers not initialized properly and causing crashes
        self.registers_to_read : list[int] = [] #= constants.Settings.IO.LJCommand.registers_to_read
        self.registers_to_read_datatypes : list[int] = [] #= constants.Settings.IO.LJCommand.registers_to_read_datatypes

        self.MultiprocessingPipe : MultiprocessPiping = MultiprocessingPipe
        self.printer : Callable = printer
        self.logger : ChildLogging = logger

        self.lookup_assignment(LOOKUP_DICT)

        #New code
        self.open_requested  = False
        self.open_args = ("T8", "USB", "ANY")

    def _define_settings(self):
        """
        This is where the settings for the GUI Helper is defined so it can be modified without
        changing the init when making child classes of GUI Helper
        """
        self.settings = constants.Settings.IO.LJCommand

        # Settings and what to describe them as in the display GUI -> Not in GUI so does not matter
        self.setting_readouts : constants.Types.ReadoutsDict = {}

    def lookup_assignment(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns the functions in this module into a LOOKUP DICT, which tells the main program this is called from what functions
        this class has which it can execute, given a key from a pipe
        """
        
        function_lookup = {
            constants.Commands.IO.LJ_ADD_READ: (self.add_read, ()),
            constants.Commands.IO.LJ_REMOVE_READ: (self.remove_read, ()), #new
            constants.Commands.IO.LJ_READ: (self.read, ()),
            constants.Commands.IO.LJ_WRITE: (self.write, ()),
            constants.Commands.IO.LJ_HANDLE: (self.set_handle, ()),
            constants.Commands.IO.LJ_AUTOREAD: (self.set_autoread, ()),
            constants.Commands.IO.LJ_READ_RATE: (self.set_read_rate, ()),
            constants.Commands.IO.LJ_CLOSE : (self.close_LJ, ()),
            constants.Commands.IO.LJ_OPEN : (self.open_LJ, ()),
        }

        LOOKUP_DICT.update(function_lookup)
        
    def add_read(self, register : tuple[int], type_data : tuple[int], replace : bool = False) -> None:
        """
        Changes the LabJack registers which are to be read and what datatype they should be interpreted as on the return
        If replace is True, then the registers to read is replaced with only what was sent, otherwise it is added, removing duplicates
        """

        if replace:
            self.registers_to_read = list(register)
            self.registers_to_read_datatypes = list(type_data)

        else:
            for i in range(len(register)):
                if register[i] not in self.registers_to_read:
                    self.registers_to_read.append(register[i])
                    self.registers_to_read_datatypes.append(type_data[i])
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, tuple(self.registers_to_read), tuple(self.registers_to_read_datatypes)) # Send the updated Registers and Datatypes back to main to be reflected in the GUI

        #IO_print(LJ_registers_to_read, LJ_registers_to_read_datatypes)

    # new method, after add_read()
    def remove_read(self, register : tuple[int]) -> None:
        """
        Removes the LabJack registers from the registers which are to be read, used when a GUI Element changes which register it reads from
        """

        for reg in register:
            if reg in self.registers_to_read:
                index = self.registers_to_read.index(reg)
                del self.registers_to_read[index]
                del self.registers_to_read_datatypes[index]

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_ADD_READ, tuple(self.registers_to_read), tuple(self.registers_to_read_datatypes)) # Send the updated Registers and Datatypes back to main to be reflected in the GUI

    
    def read(self, registers_to_read : tuple[int] | None = None, registers_to_read_datatypes : tuple[int] | None = None, handle_value : int | None = None) -> None:
        """
        Reads the Labjack with handle: handle_value, at the registers_to_read if not testing otherwise makes random numbers
        """

        #IO_print(LJ_registers_to_read, LJ_registers_to_read_datatypes)

        if isinstance(handle_value, type(None)):
            handle = self.handle
        else:
            handle = handle_value

        if isinstance(registers_to_read, type(None)) or isinstance(registers_to_read_datatypes, type(None)):
            registers = self.registers_to_read
            datatypes = self.registers_to_read_datatypes
        else:
            registers = registers_to_read
            datatypes = registers_to_read_datatypes
        

        if self.test:
            lj_values = []
            for i in range(len(registers)):
                if registers[i] < 2*7: # Analog reading
                    lj_values.append(random.random() * 10)
                elif registers[i] == 2800: # Case for DIO multiread
                    lj_values.append(random.randint(0, 8388607))
                elif registers[i] >= 2000 and registers[i] <= 2022: # DIO Reads
                    lj_values.append(random.randint(0, 1))
                else: # Assume all else is a register read that would represent some kind of value
                    lj_values.append(random.random() * 100)

            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_LOOKUP, (tuple(registers), tuple(lj_values),))
        else:
            if self.connection:
                try:
                    lj_values = ljm.eReadAddresses(handle, len(registers), registers, datatypes)
                except ljm.LJMError:
                    # A failed read is the first sign of an unplugged LabJack, confirm with the heartbeat
                    self.logger.log(self.logger.ERROR, 'LabJack read failed: ', traceback.format_exc())
                    self.check_connection(force=True)
                    return

                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_LOOKUP, (tuple(registers), tuple(lj_values),))
                # When disconnected, skip quietly: check_connection() already reported it and keeps retrying
            ''''
            if self.connection:
                lj_values = ljm.eReadAddresses(handle, len(registers), registers, datatypes)
                
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_LOOKUP, (tuple(registers), tuple(lj_values),))
            else:
                self.printer('LabJack is Disconnected, run the LJ_open() function to connect\nLabJack: Would have read from: ', registers)
                self.logger.log(self.logger.INFO, 'LabJack is Disconnected, run the LJ_open() function to connect\nLabJack: Would have read from: ', registers)
            '''
        
            
    def write(self, handle_value : int | None, registers_to_write : tuple[int], registers_to_write_datatypes : tuple[int], values_to_write : tuple[float | int]) -> None:
        """
        Writes to the LabJack with handle: handle_value, at the registers_to_writes with value of values_to_write if not testing
        """

        if isinstance(handle_value, type(None)):
            handle = self.handle
        else:
            handle = handle_value

        if not self.test:
            if self.connection:
                try:
                    ljm.eWriteAddresses(handle, len(registers_to_write), registers_to_write, registers_to_write_datatypes, values_to_write)
                except ljm.LJMError:
                    self.printer('LabJack write failed: ', traceback.format_exc())
                    self.logger.log(self.logger.ERROR, 'LabJack write failed: ', traceback.format_exc())
                    self.check_connection(force=True)
            '''
                ljm.eWriteAddresses(handle, len(registers_to_write), registers_to_write, registers_to_write_datatypes, values_to_write)
            else:
                self.printer('LabJack for handle: ', handle, ' is Disconnected, run the LJ_open() function to connect\nLabJack: Would have written to: ', registers_to_write, 'with values of: ', values_to_write)
                self.logger.log(self.logger.INFO, 'LabJack is Disconnected, run the LJ_open() function to connect\nLabJack: Would have written to: ', registers_to_write, 'with values of: ', values_to_write)
            '''
        else:
            self.printer('LabJack: Would have written to: ', registers_to_write, 'with values of: ', values_to_write)
        
    
    def set_handle(self, handle : int) -> None:
        """
        Defines the handle to use when sending the data
        """
        self.handle = handle

    def set_autoread(self, autoread : bool, freq : float | int | None = None) -> None:
        """
        Changes the autoread state and the frequency of the autoread
        """

        self.autoread = autoread

        if not isinstance(freq, type(None)):
            self.autoread_freq = freq

    def set_read_rate(self, read_rate : float | int) -> None:
        """
        Defines the read_rate to read from the labjack
        """

        self.autoread_freq = read_rate
    def set_connected(self, connected : bool) -> None:
        """
        Updates the connection state and tells main, only when it actually changes
        """
        if connected == self.connection:
            return

        self.connection = connected
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_CONNECTED, connected)

        if connected:
            self.printer('LabJack reconnected on handle: ', self.handle)
            self.logger.log(self.logger.WARNING, 'LabJack reconnected on handle: ', self.handle, '. Outputs (PWM, DIO, etc...) are back at defaults until written again')
        else:
            self.printer('LabJack DISCONNECTED on handle: ', self.handle, '. Check the USB cable and USB hub power')
            self.logger.log(self.logger.CRITICAL, 'LabJack DISCONNECTED on handle: ', self.handle, '. Check the USB cable and USB hub power')

    def check_connection(self, force : bool = False) -> None:
        """
        Heartbeat: reads a cheap register to see if the LabJack is still there.
        LJM auto-reconnects the same handle on replug, so this also detects reconnects.
        """
        if self.test or not self.open_requested:
            return 
        if not hasattr(self, 'handle'):
        #First open failed: keep retrying quietly 
            if time.time() - self.heartbeat_t_last >= 3 * self.heartbeat_period:
                #First open failed: keep retrying quietly every 3s
                self.heartbeat_t_last = time.time()
                self.open_LJ(*self.open_args, quiet=True)
            return


        # Unplugged reads can block for the LJM timeout, so retry less often while disconnected
        period = self.heartbeat_period if self.connection else 3 * self.heartbeat_period
        if not force and (time.time() - self.heartbeat_t_last) < period:
            return

        self.heartbeat_t_last = time.time()

        try:
            ljm.eReadName(self.handle, "SERIAL_NUMBER")
        except ljm.LJMError:
            self.set_connected(False)
            return

        if not self.connection:
            # Came back after a power cycle: redo the setup open_LJ() does
            try:
                ljm.eWriteName(self.handle, "DIO_EF_CLOCK0_ENABLE", 0)
            except ljm.LJMError:
                return
            self.set_connected(True)


    def close_LJ(self, handle: tuple[int, ...]):
        """
        close_LJ closes an open labjack at the provided handles
        
        :param handles: Handles of the open labjacks to be closed
        :type handles: tuple[int, ...]
        """
        #New code
        self.open_requested = False # closed  on purpose so stop retrying
        if not self.test:
            try:
                ljm.close(handle)
                self.LJ_open = False
                self.printer("LabJack with Device Handle:", handle, "Closed Sucessfully")
                self.logger.log(self.logger.INFO, "LabJack with Device Handle:", handle, "Closed Sucessfully")

                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_CONNECTED, False)
                self.connection = False

            except Exception as e:
                self.printer("Exception: ", traceback.format_exc(), "LabJack with Device Handle:", handle, "Did not Close Sucessfully. LabJack may not have been open")
                self.logger.log(self.logger.CRITICAL, "Exception: ", traceback.format_exc(), "LabJack with Device Handle:", handle, "Did not Close Sucessfully. LabJack may not have been open")
    

    def open_LJ(self, device_type : str = "T8", connection_type : str = "USB", identifier : str = "ANY", quiet : bool = False):
        """
        open_LJ opens a labjack using the provided parameters
        
        :param device_type: The Labjack device type, such as T8, T7, ANY, etc...
        :type device_type: str
        :param connection_type: The type of connection to the LabJack, USB is the fastest so it is preferred
        :type connection_type: str
        :param identifier: The Name or Identifier of the Labjack to connect to
        :type identifier: str
        
        """
        #New code
        self.open_requested = True
        self.open_args = (device_type,connection_type,identifier)
        if not self.test:
            try:
                self.handle = ljm.openS(device_type, connection_type, identifier)  # T8 device, Any connection, Any identifiers
                info = ljm.getHandleInfo(self.handle)
                self.printer("Opened a LabJack with Device type: %i, Connection type: %i,\n"
                    "Serial number: %i, IP address: %s, Port: %i,\nMax bytes per MB: %i, Handle: %i" %
                    (info[0], info[1], info[2], ljm.numberToIP(info[3]), info[4], info[5], self.handle))
                self.logger.log(self.logger.INFO, "Opened a LabJack with Device type: %i, Connection type: %i,\n"
                    "Serial number: %i, IP address: %s, Port: %i,\nMax bytes per MB: %i, Handle: %i" %
                    (info[0], info[1], info[2], ljm.numberToIP(info[3]), info[4], info[5], self.handle))

                ljm.eWriteName(self.handle, "DIO_EF_CLOCK0_ENABLE", 0) #Disables clock 0 which is clock1 and clock 2 combined to change clock properties of 1 and 2 seperately

                # Update the main process of the opened handle
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_CONNECTED, True)
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.LJ_HANDLE, self.handle)
                self.connection = True
                self.LJ_open = True
            except Exception as e:
                if not quiet:# new code
                    self.printer("Exception: ", traceback.format_exc(), "Likely could not find a Labjack to open, check the USB is plugged in on both ends and the USB Hub has power. The LabJack may also be in use by another program")
                    self.logger.log(self.logger.CRITICAL, "Exception: ", traceback.format_exc(), "Likely could not find a Labjack to open, check the USB is plugged in on both ends and the USB Hub has power. The LabJack may also be in use by another program")
    
        else:
            self.handle = 1

        