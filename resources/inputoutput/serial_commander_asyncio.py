#---------------------------------------------------------------------------------------------------
#   serial_commander.py contains all the functions for reading from the serial edevices and sending the
#   results to the GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

import asyncio
import serial_asyncio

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


class AsyncSerialProtocol(asyncio.Protocol):
    """
    AsyncSerialProtocol is a overwrite of the asncio.Protocol object for what to do when the serial_asyncio.SerialTransport object
    makes a connection, recieves data, etc...
    """
    def connection_made(self, transport : serial_asyncio.SerialTransport): # pyright: ignore[reportIncompatibleMethodOverride]
        """
        connection_made is called whenever a SerialTransport is initialized from a create_serial_connection() call
        from the underlying asyncio.Protocol class

        This connection_made() function just adds any extra things that need to be done when a connection is initialized
        for the GUI or serial_commander

        :param transport: A SerialTransport object that handles the asyncio implementation of a serial communication channel
        :type transport: serial_asyncio.SerialTransport
        """

        self.transport = transport

        # All the following is set in the add_serial() function, but needs to be defined first

        # Define a COM_port for this protocol instance
        self.COM_port : str

        # Need the default write command
        self.default_read : bytes

        # Need the number of bytes to read back on the default read
        self.read_length : int

        # Need to track what writes have been sent to the serial port, to know how many bytes to read back
        self.current_writes : list[int] = []

        # Need to track data recieved, untill it matches a len of data we expect back
        self.current_data_received : list[int] = []

        # Initialize the pipe to send data back on
        self.MultiprocessingPipe : MultiprocessPiping

        # Initialize the printer to print out errors
        self.printer : Callable

        # Initialize the logger to log errors
        self.logger : ChildLogging


    def data_received(self, data : bytes):
        """
        data_recieved is called whenever a SerialTransport object initialized from a create_serial_connection() call
        from the underlying asyncio.Protocol class for a data_recieved call

        This data_recieved() function just adds any extra things that need to be done when data is recieved from the asyncronous serial read

        :param data: The data asynchronously recieved back from a serial write
        :type data: bytes
        """

        #self.printer('Data received: ', data)

        # Update the data recieved, with new data we got
        self.current_data_received.append(int(data))

        data_len = self.current_writes[0] # Assume that the first written command is the first recieved

        if len(data) == data_len:
            # If we got the expected number of bytes back then its good data, so we send it to main
            print(self.current_data_received)
            #self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_LOOKUP, self.COM_port, bytes(self.current_data_received))
            # Remove the write from the list, since we read it
            del self.current_writes[0]

        # else we wait until the data we get is the right length by not doing anything

    def pause_reading(self):
        """
        pause_reading, stops the reading of the serial port through the SerialTransport Object
        """
        # This will stop the callbacks to data_received
        self.transport.pause_reading()

    def resume_reading(self):
        """
        resume_reading, resumes the reading of the serial through the SerialTransport Object
        """
        # This will start the callbacks to data_received again with all data that has been received in the meantime.
        self.transport.resume_reading()

'''
transport : serial_asyncio.SerialTransport
protocol : AsyncSerialProtocol

transport, protocol = await serial_asyncio.create_serial_connection(loop, AsyncSerialProtocol, '/dev/ttyUSB0', baudrate=115200)

loop = asyncio.get_event_loop()
loop.run_until_complete(reader())
loop.close()
'''

class SerialCommand(GUIHelper):
    """
    SerialCommander contains all the functions needed to translate the sent command functions in LOOKUP DICT,
    and call the correct functions to send back updated values as a result of a read/write to any serial device
    """
        
    def __init__(self, loop : asyncio.AbstractEventLoop, LOOKUP_DICT : constants.Types.LookupDict, MultiprocessingPipe : MultiprocessPiping, logger : ChildLogging , printer : Callable, test : bool = False):
        # Attributes that can be different than the settings every time, but lilely not changed in runtime
        self.name = 'Serial Commander' # Only one instace of this, so name can be hard-coded
        
        self._define_settings()

        self.test : bool = test

        self.loop : asyncio.AbstractEventLoop = loop # asyncio loop to assign tasks to such as opening serial connections or writing serial connections

        # Settings that get loaded in from the settings file, and may be changed during runtime
        self.autoread : bool = True
        self.autoread_t_last : float = 0
        self.autoread_freq : int | float = constants.Settings.IO.SerialCommand.autoread_freq

        self.serial_to_read : list[str] = []

        self.MultiprocessingPipe : MultiprocessPiping = MultiprocessingPipe
        self.printer : Callable = printer
        self.logger : ChildLogging = logger

        self.serial_connections : dict[str, tuple[serial_asyncio.SerialTransport, bytes, int, AsyncSerialProtocol]] = dict() # dict[COM_port : tuple(Serial Connection, default read command, number of return bytes)]
        self.current_writes : list[tuple[str, int, bytes]] = [] # Keeps track of the current writes, so that the serialcommander knows what it has to read later Format: tuple[COM port, number of bytes to read, command]

        self.COM_to_clear_read_buffer = []
        self.COM_to_clear_write_buffer = []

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
    
    async def async_add_serial(self, COM_port : str, COM_baudrate : int, COM_bytesize : int, COM_parity : str, COM_stopbits : float | int, timeout : float | int, default_read : bytes, read_length : int) -> None:
        """
        Adds a serial connection to the dictionary of connections, so when the COM_port read is requested the correct serial port is read from
        """
        
        if not self.test:
            try:
                transport : serial_asyncio.SerialTransport
                protocol : AsyncSerialProtocol

                transport, protocol = await serial_asyncio.create_serial_connection(self.loop, AsyncSerialProtocol, COM_port, baudrate=COM_baudrate, bytesize=COM_bytesize, parity=COM_parity, stopbits=COM_stopbits, timeout=timeout)

                # Initialize the protocol with the functions it needs to recieve reads
                protocol.MultiprocessingPipe = self.MultiprocessingPipe
                protocol.printer = self.printer
                protocol.logger = self.logger
                protocol.COM_port = COM_port
                protocol.default_read = default_read
                protocol.read_length = read_length

                serial_connection = transport, default_read, read_length, protocol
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
    
    def add_serial(self, COM_port : str, COM_baudrate : int, COM_bytesize : int, COM_parity : str, COM_stopbits : float | int, timeout : float | int, default_read : bytes, read_length : int):
            
        # Start running the coroutine returned by the async_add_serial function to start the async reading of the serial port
        self.loop.run_until_complete(self.async_add_serial(COM_port, COM_baudrate, COM_bytesize, COM_parity, COM_stopbits, timeout, default_read, read_length))

    def close_serial(self, COM_port : str) -> None:
        """
        Closes a serial connection in the dictionary of connections
        """
        skip_delete = False

        if not self.test:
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
    

    # serial_asyncio does not support reading, because data is asyncronously read and processed based on callbacks, rather than timed reads
    
    def read(self, COM_port : str, num_bytes_to_read : int) -> None:
        """
        Reads the Serial Port at COM_port by sending the read command, which will default to default read in self.serial_connections if nothing is specified
        """
        self.printer('serial_asyncio does not support reading, because data is asyncronously read and processed based on callbacks, rather than timed reads')
        self.logger.log(self.logger.INFO, 'serial_asyncio does not support reading, because data is asyncronously read and processed based on callbacks, rather than timed reads')

    def write(self, COM_port : str, num_return_bytes : int | None = None, sent_command : bytes | None = None) -> None:
        """
        Writes to the Serial Port at COM_port by sending the command, which will default to default read in self.serial_connections if nothing is specified
        """

        if not self.test:
            
            if isinstance(sent_command, type(None)):
                command = self.serial_connections[COM_port][1]
            else:
                command = sent_command
            
            if isinstance(num_return_bytes, type(None)):
                return_bytes = self.serial_connections[COM_port][2]
            else: 
                return_bytes = num_return_bytes
            
            # Add the write to the protocol, so it knows what to do when the read is returned
            self.serial_connections[COM_port][3].current_writes.append(return_bytes) # Keep track of what we wrote so we can read from that com port later

            write = self.serial_connections[COM_port][0].write(command)
            
            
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
    
    # serial_asyncio does not support reading, because data is asyncronously read and processed based on callbacks, rather than timed reads

    '''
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

        if len(self.COM_to_clear_read_buffer):
            for COM_port in self.COM_to_clear_read_buffer:
                self.serial_connections[COM_port][0].reset_input_buffer()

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
    '''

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