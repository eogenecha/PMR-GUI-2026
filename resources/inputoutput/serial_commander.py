#---------------------------------------------------------------------------------------------------
#   serial_commander.py contains all the functions for reading from the serial edevices and sending the
#   results to the GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

import time

import serial

from typing import Callable

import random

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------
import logging
from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from resources.GUI.GUI_helper import GUIHelper

import constants

class SerialCommand(GUIHelper):
    """
    SerialCommand Class Initialization
    SerialCommander contains all the functions needed to translate the sent command functions in LOOKUP DICT,
    and call the correct functions to send back updated values as a result of a read/write to any serial device
    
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
        self.name = 'Serial Commander' # Only one instace of this, so name can be hard-coded
        
        self._define_settings()

        self.test : bool = test

        # Settings that get loaded in from the settings file, and may be changed during runtime
        self.autoread : bool = True
        self.autoread_t_last : float = 0
        self.autoread_freq : int | float = constants.Settings.IO.SerialCommand.autoread_freq

        self.serial_to_read : list[str] = []

        self.MultiprocessingPipe : MultiprocessPiping = MultiprocessingPipe
        self.printer : Callable = printer
        self.logger : ChildLogging = logger

        self.serial_connections : dict[str, tuple[serial.Serial, bytes, int]] = dict() # dict[COM_port : tuple(Serial Connection, default read command, number of return bytes)]
        self.current_writes : list[tuple[str, int, bytes]] = [] # Keeps track of the current writes, so that the serialcommander knows what it has to read later Format: tuple[COM port, number of bytes to read, command]

        self.COM_to_clear_read_buffer = []
        self.COM_to_clear_write_buffer = []

        #New code
        self.serial_params : dict[str,tuple] = {} # COM_port -> setting to reopen with 
        self.reopen_period : float = 2.0
        self.reopen_period_t_last : float = 0.0

        self.lookup_assignment(LOOKUP_DICT)
        
    def _define_settings(self):
        """
        This is where the settings for the GUI Helper is defined so it can be modified without
        changing the init when making child classes of GUI Helper
        """
        self.settings = constants.Settings.IO.SerialCommand

        # Settings and what to describe them as in the display GUI -> Not in GUI so does not matter
        self.setting_readouts : constants.Types.ReadoutsDict = {}

    def lookup_assignment(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns the functions in this module into a LOOKUP DICT, which tells the main program this is called from what functions
        this class has which it can execute, given a key from a pipe
        """
        
        function_lookup = {
            constants.Commands.IO.SERIAL_INIT: (self.add_serial, ()),
            constants.Commands.IO.SERIAL_CLOSE: (self.close_serial, ()),
            constants.Commands.IO.SERIAL_READ: (self.write, ()),
            constants.Commands.IO.SERIAL_WRITE: (self.write, ()),
            constants.Commands.IO.SERIAL_AUTOREAD: (self.set_autoread, ()),
            constants.Commands.IO.SERIAL_READ_RATE: (self.set_read_rate, ()),
            constants.Commands.IO.SERIAL_ADD_READ: (self.add_read, ()),
        }

        LOOKUP_DICT.update(function_lookup)
    
    def add_serial(self, COM_port : str, COM_baudrate : int, COM_bytesize : int, COM_parity : str, COM_stopbits : float | int, timeout : float | int, default_read : bytes, read_length : int) -> None:
        """
        Adds a serial connection to the dictionary of connections, so when the COM_port read is requested the correct serial port is read from
        """
        
        if not self.test:
            self.serial_params[COM_port] = (COM_baudrate, COM_bytesize, COM_parity, COM_stopbits, timeout, default_read, read_length)
            try:
                serial_connection = serial.Serial(COM_port, baudrate=COM_baudrate, bytesize=COM_bytesize, parity=COM_parity, stopbits=COM_stopbits, timeout=timeout), default_read, read_length
                self.serial_connections.update({COM_port : serial_connection})
                self.printer("Serial Device on COM Port: ", COM_port, "Opened Sucessfully")
                self.logger.log(self.logger.INFO, "Serial Device on COM Port: ", COM_port, "Opened Sucessfully")

            except Exception as expt:
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.Main.POPUP_MESSAGE, "Exception: " + str(expt) + " Note: COM Port does likely not exist check device manager to determine which COM ports to use", "Serial Add Error:")
                self.printer(expt, "\nNote: COM Port does likely not exist check device manager to determine which COM ports to use")
                self.logger.log(self.logger.CRITICAL, expt, "\nNote: COM Port does likely not exist check device manager to determine which COM ports to use")
                
        else:
            self.serial_connections.update({COM_port : None}) # type: ignore
            
        #self.printer(self.serial_connections)

    def close_serial(self, COM_port : str) -> None:
        """
        Closes a serial connection in the dictionary of connections
        """
        skip_delete = False

        if not self.test:
            self.serial_params.pop(COM_port, None)
            try:
                self.serial_connections[COM_port][0].close()
                self.printer("Serial Device on COM Port: ", COM_port, "Closed Sucessfully")
                self.logger.log(self.logger.INFO, "Serial Device on COM Port: ", COM_port, "Closed Sucessfully")

            except Exception as expt:
                self.printer(expt, "\nNote: Likely COM Port attempting to close does not exist this can occour on initialization from multiple initializations of the COM port from loading settings")
                self.logger.log(self.logger.CRITICAL, expt, "\nNote: Likely COM Port attempting to close does not exist, this can occour on initialization from multiple initializations of the COM port from loading settings")
                skip_delete = True
        
        #self.printer(self.serial_connections)

        # If COM port did not exist then cant delete it since it was never initialized
        if not skip_delete and (COM_port in self.serial_connections.keys()):
            del self.serial_connections[COM_port]
            
            # Remove any closed serial connection from the written list so it does not try read an closed serial port
            for i in range(len(self.current_writes)):
                written_COM_Port, return_bytes, command = self.current_writes[i]
                if written_COM_Port == COM_port:
                    del self.current_writes[i]
                    break

    def add_read(self, COM_ports : tuple[str, ...], replace : bool = False) -> None:
        """
        Changes the Serial COM Ports which are to be read 
        If replace is True, then the registers to read is replaced with only what was sent, otherwise it is added, removing duplicates
        """
        if replace:
            self.serial_to_read = list(COM_ports)

        elif isinstance(COM_ports, tuple):
            for i in range(len(COM_ports)):
                if COM_ports[i] not in self.serial_to_read:
                    self.serial_to_read.append(COM_ports[i])
        else:
            if COM_ports not in self.serial_to_read:
                    self.serial_to_read.append(COM_ports)
        
        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_ADD_READ, tuple(self.serial_to_read)) # Send the updated COM Ports back to main to be reflected in the GUI

        #self.printer('Serial Autoreads: ', self.serial_to_read)
        
    def read(self, COM_port : str, num_bytes_to_read : int) -> None:
        """
        Reads the Serial Port at COM_port by sending the read command, which will default to default read in self.serial_connections if nothing is specified
        """
        if not self.test:
            #new code
            if COM_port not in self.serial_connections:
                return  # Port unplugged

            try:
                result = self.serial_connections[COM_port][0].read(num_bytes_to_read)
            except self.SERIAL_ERRORS as expt:
                self._drop_port(COM_port, expt)
                return
            #end of new code

            #result = self.serial_connections[COM_port][0].read(num_bytes_to_read)
            #self.printer("Result From Serial Read: ", COM_port, ":", result)
            if len(result) == num_bytes_to_read:
                # If we got the expected number of bytes back then its good data, so we send it to main
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_LOOKUP, COM_port, result)
            elif len(result) == 0: 
                # If it timed out and we did not recieve anything back then dont need to send it
                self.printer('The Serial Device on COM Port: ', COM_port, 'Did not recieve any data back.\nCheck if the device is powered on and correctly connected to the Serial to USB converters.\nMay also be from too fast an autoread rate if data is still being recieved.')
                self.logger.log(self.logger.ERROR, 'The Serial Device on COM Port: ', COM_port, 'Did not recieve any data back. Check if the device is powered on and correctly connected to the Serial to USB converters.\nMay also be from too fast an autoread rate if data is still being recieved.')
                self.COM_to_clear_read_buffer.append(COM_port) # Want to clear the read buffer so that we dont read the old result next loop
            else:
                # If we only got partial data, ignore it and flush the input buffer
                self.printer('The Serial Device on COM Port: ', COM_port, 'Recieved Partial data back due to timeout, or the incorrect data: ', result, "\nThis may be due to too fast an autoread rate")
                self.logger.log(self.logger.ERROR, 'The Serial Device on COM Port: ', COM_port, 'Recieved Partial data back due to timeout, or the incorrect data: ', result, "\nThis may be due to too fast an autoread rate")
                self.COM_to_clear_read_buffer.append(COM_port) # Want to clear the read buffer so that we dont read the old result next loop

        else:
            self.printer('SerialCommander: Would have read from: ', self.current_writes[0][0])

        

    def write(self, COM_port : str, num_return_bytes : int | None = None, sent_command : bytes | None = None) -> None:
        """
        Writes to the Serial Port at COM_port by sending the command, which will default to default read in self.serial_connections if nothing is specified
        """

        if not self.test:
            if COM_port not in self.serial_connections:
                return
            if isinstance(sent_command, type(None)):
                command = self.serial_connections[COM_port][1]
            else:
                command = sent_command
    
            if isinstance(num_return_bytes, type(None)):
                return_bytes = self.serial_connections[COM_port][2]
            else: 
                return_bytes = num_return_bytes

             #New Code
            try:
                self.serial_connections[COM_port][0].write(command)
            except self.SERIAL_ERRORS as expt:
                self._drop_port(COM_port, expt)
                return            
            
            self.current_writes.append((COM_port, return_bytes, command)) # Keep track of what we wrote so we can read from that com port later

            #write = self.serial_connections[COM_port][0].write(command)
        else:
            self.printer('SerialCommander: Would have written to: ', COM_port)
                

    def autowrite(self):
        """
        Does all the writes so that the autoread COM ports cab be read for thier response later
        """
        
        if self.autoread:
            for COM_port in self.serial_to_read:
                if COM_port in self.serial_connections.keys(): # Can only write to a COM port if it has been initialized
                    self.write(COM_port)
                else:
                    self.printer('SerialCommander: COM Port:', COM_port, ' does not exist to autowrite to')
                    self.logger.log(self.logger.ERROR, 'SerialCommander: COM Port:', COM_port, ' does not exist to autowrite to')
    
    def read_all_written_serial(self):
        """
        Does all the serial reads for the writes that were sent earlier
        """
    
        for COM_port, num_return_bytes, write_command in self.current_writes:
            self.read(COM_port, num_return_bytes)

        self.current_writes.clear()

    def clear_read_buffer(self):
        """
        clear_read_buffer clears the read buffer if there was a problem with the read so that unread bytes sitting in the
        read buffer do not get read as the response from the next loop
        """
#new code
        if len(self.COM_to_clear_read_buffer):
            #for COM_port in self.COM_to_clear_read_buffer:
                #self.serial_connections[COM_port][0].reset_input_buffer()
            for COM_port in self.COM_to_clear_read_buffer:
                if COM_port not in self.serial_connections:
                    continue
                try:
                    self.serial_connections[COM_port][0].reset_input_buffer()
                except self.SERIAL_ERRORS as expt:
                    self._drop_port(COM_port, expt)
            self.COM_to_clear_read_buffer = []
        

    def clear_write_buffer(self):
        """
        clear_write_buffer clears the write buffer if there is an old write which has not been read by the device yet
        This prevents old write values from being written and creating a backlog of writes of outdatated data
        """

        if len(self.COM_to_clear_write_buffer):
            for COM_port in self.COM_to_clear_read_buffer:
                self.serial_connections[COM_port][0].reset_output_buffer()

            self.COM_to_clear_write_buffer = []
    
    def set_autoread(self, autoread : bool, freq : float | int | None) -> None:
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

    #New code
    SERIAL_ERRORS = (serial.SerialException, OSError)

    def _drop_port(self, COM_port : str, expt) -> None:
        """
        Only this port failed (unplugged): close it, the other keep running
        """
        conn = self.serial_connections.pop(COM_port, None)
        if conn is not None:
            try:
                conn[0].close()
            except Exception: pass
            self.current_writes = [w for w in self.current_writes if w[0] != COM_port]
            self.COM_to_clear_read_buffer = [port for port in self.COM_to_clear_read_buffer if port != COM_port]
            self.logger.log(self.logger.CRITICAL, f"Serial Device on COM Port: {COM_port} DISCONNECTED. Exception: {expt}. Retrying every {self.reopen_period} seconds.")

    def try_reopen(self):
        """
        Reopen any ports that have been disconnected, but no open connection (unplugged, then plugged back in)
        """
        if self.test or time.time() - self.reopen_period_t_last < self.reopen_period:
            return
        self.reopen_period_t_last = time.time()
        for COM_port, (baudrate, bytesize, parity, stopbits, timeout, default_read, read_length ) in self.serial_params.items():
            if COM_port in self.serial_connections:
                continue
            try:
                serial_connection = serial.Serial(COM_port, baudrate=baudrate, bytesize=bytesize, parity=parity, stopbits=stopbits, timeout=timeout)
            except self.SERIAL_ERRORS:
                continue #Still unplugged
            self.serial_connections[COM_port] = (serial_connection, default_read,read_length)
            self.logger.log(self.logger.WARNING, f'Serial device on COM port {COM_port} reconnected')