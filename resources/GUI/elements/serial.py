#---------------------------------------------------------------------------------------------------
# Serial Class
# The class used for communication and GUI with the Serial device. This is used as a base
# class to which the specifics for each serial device is built apon
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------
# GUI Related
import dearpygui.dearpygui as dpg

# Utilities for multiprocessing and Logging
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging

# GUI Helpers
import constants
from resources.GUI import GUI_constants
from resources.GUI.GUI_element import GUIElement, LimitDataDict, ReadoutsDict, PlotDataDict
from resources.GUI.GUI_framework import GUIFramework

from typing import Callable, Any
from collections import deque
import serial
import struct

import random

SerialCommandDict = dict[tuple[int | str, ...], tuple[int | str, ...]]
"""
SerialCommandDict tells for the command sent how many return bytes the class needs to read
dict[command, number_of_return_bytes_for_command]
If a string is substituded for a command it will not be compared, as it is assumed that part of the command changes
"""

class SerialDevice(GUIElement):
    """
    Serial Device Class Initialization
    The class used for communication and GUI with a Serial Device. This is used as a base class to which the specifics for each serial device is built apon.

    Parameters
    ----------
    name : str
        The name of the component, must be unique
    COM_port : str
        The COM Port that the Serial Device is Connected to
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    device_number : int | None
        The device number that the serial device uses in commmunications. This is only applicable to devices which communicate on multi device wires. Should be None if the device does not support a device number
    num_CS : int
        The number of checksum bits that the device uses
    COM_baudrate : int
        The baudrate of the serial communication with the Serial Device
    COM_parity : str
        The pairity of the serial communication with the Serial Device
    COM_bytesize : int
        The bytesize or number of bits sent per serial communication with the Serial Device
    COM_stopbits : int
        The stopbits or number of stop bits sent per serial communication with the Serial Device
    COM_timeout : int | float
        The amount of time to wait before timing out the Serial Device, when not recieving a response
    limits : LimitDataDict | None
        The Limits in the form of a LimitDataDict that apply to the readouts for this class
    default_plot_len : int
        The default number of samples that are stored in the plot
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    bypass : bool
        The boolean that specifies if to bypass the IO process, but instead read from the Serial Device directly.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """

    def __init__(self, 
                 name : str,
                 COM_port : str,
                 time_start : float, 
                 MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                 logger : ChildLogging,
                 printer : Callable,
                 device_number : int | None = None,
                 num_CS : int = constants.Settings.IO.Serial.num_CS,
                 COM_baudrate : int = 9600,
                 COM_parity : str = serial.PARITY_NONE,
                 COM_bytesize : int = serial.EIGHTBITS,
                 COM_stopbits : int = serial.STOPBITS_ONE,
                 COM_timeout : int | float = 1/1000, # Wait max 1ms for response to not delay other serial and LJ reads
                 limits : LimitDataDict | None = None,
                 default_plot_len : int = 6000,
                 test : bool = False, 
                 bypass : bool = False,
                 pos : tuple[int, int] = (0, 0)
                 ) -> None:

        self._define_settings()
        
        self.name = name

        self._status = False
        self.frames_data_not_set = 0
        self.track_status = True

        self.test = test

        self.bypass = bypass

        self.pos = pos

        self._define_readouts()

        self.GUI_attribute_names = self.readouts.keys()

        # Limits optional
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

        self.tag_sys_status_button = self.name + "_System_Status_Button"

        self.MultiprocessingPipe = MultiprocessingPipe

        self.printer = printer
        self.logger = logger

        # Serial Specific
        self.num_CS = num_CS

        if isinstance(device_number, type(None)):
            self.use_device_adress = False
        else:
            self.use_device_adress = True
            
        self.device_number = device_number
        self.timeout = COM_timeout

        self._COM_port = COM_port
        self._COM_baudrate = COM_baudrate
        self._COM_parity = COM_parity
        self._COM_stopbits = COM_stopbits
        self._COM_bytesize = COM_bytesize

        self.current_writes : list[list[int]] = []

        self._define_serial_command_lookup()

        self._define_default_read()

        self.initialize_serial()
            
        self.GUI_Framework = GUIFramework(self, time_start, default_plot_len)

    #-------------------------------------------------------------------------------------------------------
    # COM port number
    @property
    def COM_port(self):
        return self._COM_port
    
    @COM_port.setter
    def COM_port(self, value : str):
        # Remove old COM port reference and close the serial connection with the old COM port
        # Only if this device still owns it, another device may have already taken it over (e.g. two devices swapping COM ports)
        if self.serial_lookup_dict.get(self._COM_port, (None,))[0] == self.recieve_read:
            del self.serial_lookup_dict[self._COM_port]
            self.close_serial()

        # Initialize the new COM Port
        self._COM_port = value
        self.initialize_serial()
        # Assign new reference
        self.serial_assign_lookup_dict(self.serial_lookup_dict)

    @COM_port.getter
    def COM_port(self):
        return self._COM_port
    
    #-------------------------------------------------------------------------------------------------------
    # COM baudrate number
    @property
    def COM_baudrate(self):
        return self._COM_baudrate
    
    @COM_baudrate.setter
    def COM_baudrate(self, value : int):
        self._COM_baudrate = value
        self.close_serial()
        self.initialize_serial()

    @COM_baudrate.getter
    def COM_baudrate(self):
        return self._COM_baudrate
    
    #-------------------------------------------------------------------------------------------------------
    # COM parity number
    @property
    def COM_parity(self):
        return self._COM_parity
    
    @COM_parity.setter
    def COM_parity(self, value : str):
        self._COM_parity = value
        self.close_serial()
        self.initialize_serial()

    @COM_parity.getter
    def COM_parity(self):
        return self._COM_parity
    
    #-------------------------------------------------------------------------------------------------------
    # COM bytesize number
    @property
    def COM_bytesize(self):
        return self._COM_bytesize
    
    @COM_bytesize.setter
    def COM_bytesize(self, value : int):
        self._COM_bytesize = value
        self.close_serial()
        self.initialize_serial()

    @COM_bytesize.getter
    def COM_bytesize(self):
        return self._COM_bytesize

    #-------------------------------------------------------------------------------------------------------
    # COM stopbits number
    @property
    def COM_stopbits(self):
        return self._COM_stopbits
    
    @COM_stopbits.setter
    def COM_stopbits(self, value : int):
        self._COM_stopbits = value
        self.close_serial()
        self.initialize_serial()

    @COM_stopbits.getter
    def COM_stopbits(self):
        return self._COM_stopbits

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.Serial

        self.setting_readouts : ReadoutsDict = {
            'COM_port' : ('COM Port', 'Changes the COM port the device is connected to. Format must include COM. EX: "COM4"', 'Port', '[COM Port]', 'Input Text', ("COMX", )),
            'COM_baudrate' : ('COM Baudrate', 'Changes the baudrate of the serial connection', 'Baudrate', '[Baudrate]', 'Input Int', ()),
            'COM_parity' : ('COM Parity', 'Changes the parity of the serial connection. Options are: None : "N", Even : "E", Odd : "O", Mark : "M", Space : "S", ', 'Pairity', '[Parity]', 'Input Text', ("Parity", )),
            'COM_bytesize' : ('COM Bytesize', 'Changes the bytesize of the serial connection. Options range from 5 bits to eight bits (5-8), ', 'Bytesize', '[Bytesize]', 'Input Int', ()),
            'COM_stopbits' : ('COM Stopbits', 'Changes the stopbits of the serial connection. Options are 1, 1.5, 2, ', 'Stopbits', '[Stopbits]', 'Input Float', ('%.1f',)),
      }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
       
        self.readouts : ReadoutsDict = {
            'readout_0' : ('Display Name', 'Readout Description 1', 'Unit Descriptor', '[Display Unit]', 'Analog', ('%.1f',)),
            'input_0' : ('Display Name 1', 'Readout Description 2', 'Unit Descriptor1', '[Display Unit 1]', 'Drag Float', ('%.1f', 0, 100, 10)),
            'button_0' : ('Display Name 2', 'Readout Description 3', 'Unit Descriptor2', '[Display Unit 2]', 'Button', ('On/Off',))
        }


    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Display Name' :  ('readout_0', 'Unit Descriptor', '[Display Unit]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                                'Display Name 1' :  ('input_0', 'Unit Descriptor1', '[Display Unit 1]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }  

    def _define_serial_command_lookup(self):
        """
        This is where the serial lookup is defined so it can be modified without changing the init when
        making child classes of SerialDevice
        """

        self.serial_command_lookup : SerialCommandDict = {
                (0x03, 0x11, 0x10, 0x00) : (0x11, 0x00), # Example of how to use
            } 
    
    def _define_default_read(self):
        """
        This is where the serial default read is defined, so read() can be called without a command argument if desired
        """

        self.default_read : list[int] = []

    def serial_assign_lookup_dict(self, LOOKUP_DICT : constants.Types.SerialLookupDict):
        """
        Assigns the COM port for the device to the serial lookup dict, so the main program knows what device gets
        data from the COM port specified.
        """
        
        function_lookup = {
            self.COM_port : (self.recieve_read, ())
        }

        LOOKUP_DICT.update(function_lookup)
        
        self.serial_lookup_dict = LOOKUP_DICT # Store the lookup dict, so we can change it later, since its passed by reference, changes done in this class will still be reflected
        
    
    def CS_calculation (self, command : list[int]) -> list[int]:
        """
        Checksum calculation formula to verify if the data was recieved correctly
        """
        return [0]
        
    def CS_append (self, command : list[int]) ->  list[int]:
        """
        Appends the checksum to the command to be sent to the device
        """
        CS = self.CS_calculation(command)
        
        CS_command = command + CS

        return CS_command
    
    '''
    def device_num_append (self, command : list[int]) ->  list[int]:
        """
        Appends the device number to the front of the command to be sent to the device, if using a communication format
        in which multiple devices are connected to the same wires
        """
        
        if self.use_device_adress:
            device_num_command = [self.device_number] + command
        else:
            device_num_command = command
            
        return device_num_command # pyright: ignore[reportReturnType] -> If self.use_device_adress True then not None
    '''

    def CS_verification (self, recieved_data : list[int]) -> bool:
        """
        Checks the recieved data by computing the correct checksum for the recieved data and
        verifying that it matches what was sent by the device
        """

        checksum = self.CS_calculation(recieved_data[:-self.num_CS])
        
        #self.printer("Checksum Calculation", [hex(byte) for byte in checksum], "Recieved Checksum Data: ", [hex(byte) for byte in recieved_data[-self.num_CS:]])

        if checksum == recieved_data[-self.num_CS:]:
            return True
        else:
            return False

    def prepare_write(self, command : list[int]) -> bytes:
        """
        This funcion adds the checksum value and optional device number to the command to be sent to the serial device
        """

        #command_device_num = self.device_num_append(command)

        self.current_writes.append(command)

        # Get the checksum
        return bytes(self.CS_append(command))

    def verify_read(self, read_data : list[int]) -> bool: #, match : bool = False
        """
        This function verifies the data recieved back from the serial read was correct
        """

        # Verify the result is as expected with the checksum
        verification = self.CS_verification(read_data)

        # Match the return bytes to verify if something is correct
        '''
        byte_error = False
        if match:
            # Only part of the command actually specifies the number of return bytes so we slice it for the lookup
            command_type_bytes = self.current_writes.pop(0)[1:3]
            for byte_num in range(len(read_data)):
                if not isinstance(read_data[byte_num], str) and read_data[byte_num] != self.serial_command_lookup[tuple(command_type_bytes)][byte_num]:
                    byte_error = True
        '''
        if verification:  # and not byte_error
            return True
        else:
            self.printer('The ', self.name, 'Serial Device recieved an incorrect response from the device')
            self.logger.log(self.logger.ERROR, 'The ', self.name, 'Serial Device recieved an incorrect response from the device')
            return False

    def find_serial_command(self, command_to_find : list[int]):
        """
        Because each serial command can be different, for different write values a dictionary cant be used to store all versions
        This function looks for the matching command, with the command given
        """

        for command in self.serial_command_lookup.keys():
            command_match = True
            for i in range(len(command)):
                command_match &= (isinstance(command[i], str) or command_to_find[i] == command[i])

            if command_match:
                return command

        raise Exception('No valid command found in find_serial_command() for' + ' ' + str(command_to_find) + ' ' + ', if the command sent is valid add it to self.serial_command_lookup')

    
    def serial_write_read (self, command : list[int]) -> None: 
        """
        #This function is only to be used when bypass=True

        Both serial writes and reads require a write to tell the device what to read back

        Reads:
            Write is to tell what registers in the target device to read
            Returns are the reads back from the device

        Writes:
            Writes data to the device directly, such as a calibration
            Return values are usually verification the write was sucessful

        Use match to specfy if specifically on writes to check the write was sucessful you require that
        the recieved result follows a specific format as specified in the self.serial_command_lookup dict

        Ex:
        self.serial_command_lookup = {('Device Number', 0x03, 0x01, 'Number of Data Recieved', 'Data1', 'Data2', 'Checksum')}
        [0x10, 0x03, 0x01, 0x02, 0x12, 0x16, 0x11] <- recieved command
        

        """

        command_CS = self.prepare_write(command)

        # Write the data to the device so it can send back what we requested to read
        write = self.Serial.write(bytearray(command_CS))

        # Read the number of bytes we expect from the serial_command_lookup
        result = self.Serial.read(len(self.serial_command_lookup[self.find_serial_command(command)]))
        
        #print(result)
        verified = self.verify_read(list(result))

        if verified:
            self.set(result)

    def write(self, command : list[int] | None = None):
        """
        This function will write the data to the target device
        If bypass is enabled it will skip input_output.py
        Otherwise it will add it to the pipe queue, for input_output.py to send it
        """ 

        if not isinstance(command, type(None)):
            if self.test:
                pass
            elif self.bypass:
                self.serial_write_read(command)
            else:
                self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_WRITE, self.COM_port, len(self.serial_command_lookup[self.find_serial_command(command)]), self.prepare_write(command)) #self.device_num_append(
                                                        
        else:
            self.printer('The ', self.name, 'Serial Device does not support write() without a command argument')
            self.logger.log(self.logger.ERROR, 'The ', self.name, 'Serial Device does not support write() without a command argument')

        
    def read(self, command : list[int] | None = None):
        """
        This function will read the current value from the device
        If bypass is enabled it will immediately read from the device
        Otherwise it will add it to the pipe queue, for input_output.py to get it for you
        """

        if isinstance(command, type(None)):
            command = self.default_read
        
        if self.test:
            pass
        elif self.bypass:
            self.serial_write_read(command)
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_READ, self.COM_port, len(self.serial_command_lookup[self.find_serial_command(command)]), self.prepare_write(command)) # self.device_num_append(command)
         

    def add_read(self, command : list[int] | None = None):
        """
        Instead of having to send a read command and flooding the pipe with requests this adds the read to an autoread function in input_output.py
        so it is automatically read and sent back for you
        """ 

        if isinstance(command, type(None)):
            command = self.default_read

        if self.test or self.bypass:
            pass
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_ADD_READ, self.COM_port)
                                                    
    
    def recieve_read(self, read : bytes):
        """
        Recieves the read result from the io process and verifies its correct, then sets the new updated values
        IO SerialCommander already checks for the correct number of return bytes, this checks the Checksum on the read
        """

        verified = self.verify_read(list(read)) # Verify that the data received is correct

        if verified:
            self.set(read) # Only if the data was correct set the new values of the data
        
    def set(self, updated_value : bytes) -> None:
        """
        Sets the new values for the element from the IO process
        """

        # If the Serial Device supports set(), then it can be used to know if the Serial device is working correctly, as when set() is called it means it is recieving data
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0
        
        # Example: self.CO2_reading = struct.unpack('>H', updated_value[3:5])[0] # 0-5000ppm

        self.printer('The ', self.name, 'Serial Element does not support set()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'Serial Element does not support set()')
        
    def initialize_serial(self) -> None:
        """
        Starts a serial connection with the target COM Port
        """

        if self.test:
            pass
        elif self.bypass:
            self.Serial = serial.Serial(self.COM_port, baudrate=self.COM_baudrate, bytesize=self.COM_bytesize, parity=self.COM_parity, stopbits=self.COM_stopbits, timeout=self.timeout)
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_INIT, self.COM_port, self.COM_baudrate, self.COM_bytesize, self.COM_parity, self.COM_stopbits, self.timeout, bytes(self.prepare_write(self.default_read)), len(self.serial_command_lookup[self.find_serial_command(self.default_read)]))

    def close_serial(self) -> None:
        """
        Closes a serial connection with the target COM Port, so the parameters of the serial connection can be changed
        """

        if self.test:
            pass
        elif self.bypass:
            self.Serial.close()
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_CLOSE, self.COM_port)

    def calibrate(self, calibration_value : int):
        """ Calibrates the Serial Device to the set value
        """
        self.printer('The ', self.name, 'GUI Element does not support calibrate()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support calibrate()')

    def change_device_address(self, new_device_number : int):
        """ Changes the Serial Device adress to the set value
        """
        self.printer('The ', self.name, 'GUI Element does not support change_device_address()')
        self.logger.log(self.logger.ERROR, 'The ', self.name, 'GUI Element does not support change_device_address()')