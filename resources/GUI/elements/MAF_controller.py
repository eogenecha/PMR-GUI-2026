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

from resources.GUI.elements.serial import SerialDevice, SerialCommandDict

from typing import Callable, Any
from collections import deque
import serial
import struct
import crcmod

import random

class MAFController(SerialDevice):

    """
    MAF Controller Class Initialization
    The class used for communication and GUI with the MAF Controller Device.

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

    Fmeasure: Measures the flow
        Write Format:
                        Address,  Function Code, Starting Address (2 byte), Number of Words to Read (2 bytes), CRC16 (2 Bytes)
        wrt = s.write([0x01,        0x03,         0xA1, 0x00,                 0x00, 0x02,                     0xE7, 0xF7])

        Response Format
                    Address,  Function Code, Data Length,   Data (float, 4 bytes),      CRC16 (2 Bytes)
        wrt = s.write([0x01,        0x03,         0x04,      0x42, 0x5C, 0x00, 0x00,     0x2E, 0x59])
    
    Fsetpoint: Sets the flow setpoint
        Write Format:
                        Address,  Function Code, Starting Address (2 byte), Number of Words to Read (2 bytes), Byte count, Data (float, 4 bytes),      CRC16 (2 Bytes)
        wrt = s.write([0x01,        0x10,         0xA1, 0x18,                 0x00, 0x02,                       0x04,       0x42, 0x5c, 0x00, 0x00,     0xE7, 0xF7])

        Response Format
                    Address,  Function Code,    Starting Address (2 byte),   Number of Words (2 bytes),      CRC16 (2 Bytes)
        wrt = s.write([0x01,        0x10,         0xA1, 0x18,                 0x00, 0x02,                      0xE7, 0xF7])
    
    Current Device settings:
        Pairity = Even
        Baud = 19200
        Slave Address = 1

    """

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.Serial

        self._calibration = 0
        self._control_mode = 0 #tells which control mode, GUI uses 0 (4.1 Special Parameters, Manual)

        self.setting_readouts : ReadoutsDict = {
            'COM_port' : ('COM Port', 'Changes the COM port the device is connected to. Format must include COM. EX: "COM4"', 'Port', '[COM Port]', 'Input Text', ("COMX", )),
            'COM_baudrate' : ('COM Baudrate', 'Changes the baudrate of the serial connection', 'Baudrate', '[Baudrate]', 'Input Int', ()),
            'COM_parity' : ('COM Parity', 'Changes the parity of the serial connection. Options are: None : "N", Even : "E", Odd : "O", Mark : "M", Space : "S", ', 'Pairity', '[Parity]', 'Input Text', ("Parity", )),
            'COM_bytesize' : ('COM Bytesize', 'Changes the bytesize of the serial connection. Options range from 5 bits to eight bits (5-8), ', 'Bytesize', '[Bytesize]', 'Input Int', ()),
            'COM_stopbits' : ('COM Stopbits', 'Changes the stopbits of the serial connection. Options are 1, 1.5, 2, ', 'Stopbits', '[Stopbits]', 'Input Float', ('%.1f',)),
            'control_mode' : ('Control Mode', 'Sets where the controller takes its setpoint from. 0 = Bus/RS232, 1 = Analog Input, 3 = Valve closed, 8 = Valved fully open', 'Mode', '[-]', 'Input Int', ()),
            'calibration' : ('Calibration', 'Calibrates the pressure sensor readout such that the current reading is treated as the value specified', 'Pressure', '[kPa]', 'Input Float', ('%.3f',)),

        }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        self.flow = 0
        self._setpoint = 0

        self.crc16_func = crcmod.Crc(0x18005, rev=True, initCrc=0xFFFF, xorOut=0x0000) #0x18005 rev = 0x1A001

        self.readouts : ReadoutsDict = {
            'flow' : ('Flow', 'The Flow read by the flow sensor', 'Flow', '[in/min]', 'Analog', ('%.2f',)),
            'setpoint' : ('Setpoint', 'The Flow the MAF controller is told to hold', 'Setpoint', '[in/min]', 'Input Float', ('%.2f',))
        }

    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        self.plot_data : PlotDataDict = {
            'Main Readouts' : {'Flow' :  ('flow', 'Flow', '[in/min]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),
                               'setpoint' : ('setpoint', 'Flow', '[in/min]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len))}
        }  

    def _define_serial_command_lookup(self):
        """
        This is where the serial lookup is defined so it can be modified without changing the init when
        making child classes of SerialDevice

        Register addresses are the PDU addresses from the Modbus manual 9.17.035 section 4.2.6
        """
        if not isinstance(self.device_number, int):
            self.printer('The ', self.name, 'MAF Controller was initialized without a valid device_number')
            self.logger.log(self.logger.CRITICAL, 'The ', self.name, 'MAF Controller was initialized without a valid device_number')
            raise Exception
        else:
            self.serial_command_lookup : SerialCommandDict = {
                    # Read Fmeasure (0xA100, 2 registers, float) 
                    (self.device_number, 0x03, 0xA1, 0x00, 0x00, 0x02) : (self.device_number, 0x03, 0x04, 'Data 1', 'Data 2', 'Data 3', 'Data 4', 'CRC_low', 'CRC_high'),
                    # Write Setpoint (0x0021, integer 0-32000)
                    #(self.device_number, 0x06, 0x00, 0x21, 'value high', 'value low') : (self.device_number, 0x06, 0x00, 0x21, 'value high', 'value low', 'CRC_low', 'CRC_high'),
                    # Write Control Mode (0x0024)
                    (self.device_number, 0x06, 0x00, 0x24, 0x00, 'control mode') : (self.device_number, 0x06, 0x00, 0x24, 0x00, 'control mode', 'CRC_low', 'CRC_high'),
                    # Write Init Reset (0x000A), 64 = unlock, 82 = lock 
                    (self.device_number, 0x06, 0x00, 0x0A, 0x00, 'init reset') : (self.device_number, 0x06, 0x00, 0x0A, 0x00, 'init reset', 'CRC_low', 'CRC_high'),
                    # Write Calibration Mode (0x0E61), 0 = idle, 9 = start zeroing 
                    (self.device_number, 0x06, 0x0E, 0x61, 0x00, 'calibration mode') : (self.device_number, 0x06, 0x0E, 0x61, 0x00, 'calibration mode', 'CRC_low', 'CRC_high'),
                    # Read Calibration Mode (0x0E61, 1 register)
                    (self.device_number, 0x03, 0x0E, 0x61, 0x00, 0x01) : (self.device_number, 0x03, 0x02, 'Status high', 'Status low', 'CRC_low', 'CRC_high'),
                    # Write Wink (0x0000), 0x3900 = blink the LEDs for 9 seconds
                    #(self.device_number, 0x06, 0x00, 0x00, 0x39, 0x00) : (self.device_number, 0x06, 0x00, 0x00, 0x39, 0x00, 'CRC_low', 'CRC_high'),
                    # Write Modbus slave address (0x0FAA) 
                    #(self.device_number, 0x06, 0x0F, 0xAA, 0x00, 'new device number') : (self.device_number, 0x06, 0x0F, 0xAA, 0x00, 'new device number', 'CRC_low', 'CRC_high'),
                    # Write Fsetpoint (0xA118, 2 registers, float) with function 0x10 
                    # Keep this one LAST: it is 11 bytes long, and find_serial_command() would index past the end of a 6-byte command if it got to this key first
                    (self.device_number, 0x10, 0xA1, 0x18, 0x00, 0x02, 0x04, 'float 1', 'float 2', 'float 3', 'float 4') : (self.device_number, 0x10, 0xA1, 0x18, 0x00, 0x02, 'CRC_low', 'CRC_high'),
            }
    
    def _define_default_read(self):
        """
        This is where the serial default read is defined, so read() can be called without a command argument if desired
        """

        if not isinstance(self.device_number, int):
            self.printer('The ', self.name, 'MAF controller sensor was initialized without a valid device_number')
            self.logger.log(self.logger.CRITICAL, 'The ', self.name, 'MAF controller sensor was initialized without a valid device_number')
            raise Exception
        else:
            self.default_read : list[int] = [self.device_number, 0x03, 0xA1, 0x00, 0x00, 0x02] #Fmeasure

    #-------------------------------------------------------------------------------------------------------
    #Setpoint Property

    @property
    def setpoint(self):
        return self._setpoint

    @setpoint.setter
    def setpoint(self, value : float):
        self.set_setpoint(value)

    @setpoint.getter
    def setpoint(self):
        return self._setpoint
    #------------------------------------------------------------------------------------------------------
    #Control Mode Property

    @property
    def control_mode(self):
        return self._control_mode

    @control_mode.setter
    def control_mode(self, value : int):
        self._control_mode = value
        self.set_control_mode(value)

    @control_mode.getter
    def control_mode(self):
        return self._control_mode

    #-------------------------------------------------------------------------------------------------------
    # Calibration Property
    @property
    def calibration(self):
        return self._calibration
    
    @calibration.setter
    def calibration(self, value : int):
        self._calibration = value
        self.calibrate(value)

    @calibration.getter
    def calibration(self):
        return self._calibration


    def CS_calculation (self, command : list[int]) -> list[int]:
        """
        Checksum calculation formula to verify if the data was recieved correctly

        Checksum calculation: CRC 16
        """
        # Reset it to default CRC, since CRC on send side does not ever update
        # This is because the add_read() function sends the current CRC to the IO process, but then it never updates
        # So in the CS_Calculation we also cannot update the CRC value, so we keep copying the original that matches the state of the IO CRC
        self.crc16_recieve_func = self.crc16_func.copy()

        # Find the CRC of the command using the reset CRC
        self.crc16_recieve_func.update(bytearray((command))) 

        res = self.crc16_recieve_func.crcValue

        byte1, byte2 = res.to_bytes(2, 'little') # Unpack the CRC into bytes

        #print(hex(byte1), hex(byte2)) #0x25CF

        return [byte1, byte2]
    
    def set(self, updated_value : bytes) -> None:
        """
        Sets the new values for the element from the IO process

        Unpacks the result from a read() to get the pressure on the specified Sensor
        
        Sets device status to True as data is being recieved and set
        """
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0
        # -Calibration write replies (function 0x10) also arrive here, only unpack the read reply (function 0x03)
        # +Write echoes (0x06) need no unpacking
        
        function_code = updated_value[1]

        if function_code == 0x03:
            if updated_value[2] == 0x04:
              #Fmeasure float: 
              self.flow = struct.unpack('>f', updated_value[3:7])[0]

            elif updated_value[2] == 0x02:
                #Calibration status: 
                cal_status = struct.unpack('>H', updated_value[3:5])[0]
                self._handle_calibration_status(cal_status) 

        elif function_code == 0x10:
            #Fsetpoint write
            self.logger.log(self.logger.INFO, 'The', self.name, 'MAF controller setpoint was successfully written to the device', self.setpoint)

            if self._cal_step_index is not None:
                self._next_calibration_step()

        elif function_code == 0x06:
            #calibration mode write, control mode write, init reset write, setpoint write, device address write
            if self._cal_step_index is not None:
                self._next_calibration_step()
    #UNTIL HERE
    
    CAL_STATUS_MESSAGES = {
        0x0002 : "Reference information not received / unavailable",
        0x0003 : "Signal unstable or out of range",
        0x0004 : "Slope or offset out of allowable range",
        }

    def calibrate(self, calibration_value : float):
        """ Zero-calibrates the sensor: the current pressure becomes the sensor's lower range limit.
            The P400 does not support calibrating to an arbitrary value.
        """
        if calibration_value != 0:
            self.GUI_Framework.popup_message("This sensor only supports zero calibration. Enter 0 with the sensor vented to atmosphere.", "Pressure Calibration Error:")
            return

        self._cal_poll_count = 0
        self.write([self.device_number, 0x06, 0x30, 0x01, 0x00, 0x01])   # Step 1: start
        self.read([self.device_number, 0x03, 0x30, 0x03, 0x00, 0x01])    # Step 2: ask for status

    def _handle_calibration_status(self, cal_status : int):
        if cal_status == 0x0001 and self._cal_poll_count < 10:           # Still in progress, ask again
            self._cal_poll_count += 1
            self.read([self.device_number, 0x03, 0x30, 0x03, 0x00, 0x01])
            return

        if cal_status != 0x0000:
            msg = self.CAL_STATUS_MESSAGES.get(cal_status, f"Unknown status {cal_status:#06x}")
            self.GUI_Framework.popup_message(msg, "Pressure Calibration Error:")
            self.logger.log(self.logger.ERROR, 'The ', self.name, 'calibration failed: ', msg)

        self.write([self.device_number, 0x06, 0x30, 0x04, 0x00, 0x01])   # Step 3: exit (and save if successful)
     
    def change_device_address(self, new_device_number : int):
        """ Changes the Address the Command are sent to
            In RS485, each device has its own slave address so the slave address in the message being sent has to match the slave address of the device
        """
        '''
        if (new_device_number < 1) or (new_device_number > 255):
            self.printer('The ', self.name, "Valid Range of device address is from 1-255 only")
            self.logger.log(self.logger.ERROR, 'The ', self.name, "Valid Range of device address is from 1-255 only")
        '''
        if (new_device_number < 1) or (new_device_number > 247):
            self.printer('The ', self.name, "Valid Range of device address is from 1-247 only")
            self.logger.log(self.logger.ERROR, 'The ', self.name, "Valid Range of device address is from 1-247 only")
        else:
            change_device_command = [self.device_number, 0X06, 0x00, 0x00, 0x00, new_device_number] 
            #change_device_command = [self.device_number, 0x06, 0x11, 0x00, 0x00, new_device_number]

            self.write(change_device_command)

            self.device_number = new_device_number

    def set_unit(self, unit_code : int = 1):
        """ Sets the unit the sensor reports in (register 0x2600). 1 = kPa, which the GUI expects """
        self.write([self.device_number, 0x06, 0x26, 0x00, 0x00, unit_code])


    def initialize_serial(self) -> None:
        """
        Starts a serial connection with the target COM Port for the pressure sensor

        This needs to be overrriden from the serial class because the CRC calculation has to be reset when we re-initialize
        """
        self.crc16_func = crcmod.Crc(0x18005, rev=True, initCrc=0xFFFF, xorOut=0x0000) #0x18005 rev = 0x1A001

        if self.test:
            pass
        elif self.bypass:
            self.Serial = serial.Serial(self.COM_port, baudrate=self.COM_baudrate, bytesize=self.COM_bytesize, parity=self.COM_parity, stopbits=self.COM_stopbits, timeout=self.timeout)
        else:
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.IO.SERIAL_INIT, self.COM_port, self.COM_baudrate, self.COM_bytesize, self.COM_parity, self.COM_stopbits, self.timeout, bytes(self.prepare_write(self.default_read)), len(self.serial_command_lookup[self.find_serial_command(self.default_read)]))
   
    