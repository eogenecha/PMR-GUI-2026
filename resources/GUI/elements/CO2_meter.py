#---------------------------------------------------------------------------------------------------
# CO2 Meter Class
# The class used for communication and GUI with the CO2 Meter Device.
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

import random

class CO2Meter(SerialDevice):
    """
    CO2 Class Initialization
    The class used for communication and display of the GUI with the CO2 Meter Device.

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
    
    Write Format:
                    Start Symbol,   Length,  Command,      Data 1 …… Data n.      Check Sum
        wrt = s.write([0x11,        0x02,      0x01            0x01, ...  0x01,        0xEB])
    
    Response Format:
                        Read Symbol,   Length,  Command,      Data 1 …… Data n.      Check Sum
            wrt = s.write([0x16,        0x16,      0x01,      0x01, ... 0x01,            0xEB])

    Current Device settings:
        Pairity = None
        Baud = 9600
        Slave Address = 1

    """

    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.IO.Serial

        self._calibration = 0

        self.setting_readouts : ReadoutsDict = {
            'COM_port' : ('COM Port', 'Changes the COM port the device is connected to. Format must include COM. EX: "COM4"', 'Port', '[COM Port]', 'Input Text', ("COMX", )),
            'COM_baudrate' : ('COM Baudrate', 'Changes the baudrate of the serial connection', 'Baudrate', '[Baudrate]', 'Input Int', ()),
            'COM_parity' : ('COM Parity', 'Changes the parity of the serial connection. Options are: None : "N", Even : "E", Odd : "O", Mark : "M", Space : "S", ', 'Pairity', '[Parity]', 'Input Text', ("Parity", )),
            'COM_bytesize' : ('COM Bytesize', 'Changes the bytesize of the serial connection. Options range from 5 bits to eight bits (5-8), ', 'Bytesize', '[Bytesize]', 'Input Int', ()),
            'COM_stopbits' : ('COM Stopbits', 'Changes the stopbits of the serial connection. Options are 1, 1.5, 2, ', 'Stopbits', '[Stopbits]', 'Input Float', ('%.1f',)),
            'calibration' : ('Calibration', 'Calibrates the CO2 Meter such that the current reading is treated as the value specified', 'Concentration', '[ppm]', 'Input Float', ('%.1f',)),

        }

    def _define_readouts(self):
        """
        This is where the readouts for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        self.CO2 = 0
        self.VOC = 0
        self.RH = 0
        self.temperature = 0
        self.PM_2_5 = 0

        self.readouts : ReadoutsDict = {
            'CO2' : ('CO2', 'The Concentration of Carbon Dioxide in the air read by the CO2 Meter', 'Concentration', '[ppm]', 'Analog', ('%i',)),
            'VOC' : ('VOC', 'The concentration of Volatile Organic Compounds in the air read by the CO2 Meter. This is specified in levels from 0-3, 3 being the highest. Refer to the datasheet for more informaiton', 'Level', '[N/A]', 'Analog', ('%i',)),
            'RH' : ('RH', 'The Relative Humidity of the air read by the CO2 Meter', 'Relative Humidity', '[%RH]', 'Analog', ('%.1f',)),
            'temperature' : ('Temperature', 'The Temperature of the air read by the CO2 Meter', 'Temperature', '[°C]', 'Analog', ('%.1f',)),
            'PM_2_5' : ('PM 2.5', 'The Concentration of Particulate Matter of sizes 2.5um or above in the air read by the CO2 Meter', 'PM', '[ug/m3]', 'Analog', ('%i',))
        }


    def _define_plot_data(self):
        """
        This is where the plot data for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """

        self.plot_data : PlotDataDict = {
            'Emissions' : {'CO2' :  ('CO2', 'Concentration', '[ppm]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                                'VOC' :  ('VOC', 'Level', '[N/A]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                                'PM 2.5' :  ('PM_2_5', 'PM', '[ug/m3]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),},
                                
            'Air Properties' : {'Temperature' :  ('temperature', 'Temperature', '[°C]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)), 
                                'RH' :  ('RH', 'Relative Humidity', '[%RH]', deque([], maxlen=self.default_plot_len), deque([], maxlen=self.default_plot_len)),}

        }  

    def _define_serial_command_lookup(self):
        """
        This is where the serial lookup is defined so it can be modified without changing the init when
        making child classes of SerialDevice
        """

        self.serial_command_lookup : SerialCommandDict = {
                (0x11, 0x02, 0x01, 0x01) : (0x16, 0x16, 0x01, 'DF1', 'DF2', 'DF3', 'DF4', 'DF5', 'DF6', 'DF7', 'DF8', 'DF9',
                                             'DF10', 'DF11', 'DF12', 'DF13', 'DF14', 'DF15', 'DF16', 'DF17', 'DF18', 'DF19',
                                               'DF20', 'DF21', 'CheckSum'), # Read all
                (0x11, 0x03, 0x03, 'Data 1', 'Data 2') : (0x16, 0x01, 0x03, 0xE6) # Set CO2 calibration
            } 
    
    def _define_default_read(self):
        """
        This is where the serial default read is defined, so read() can be called without a command argument if desired
        """

        self.default_read : list[int] = [0x11, 0x02, 0x01, 0x01]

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

        Checksum calculation: Cumulative sum of data = 256 - (HEAD+LEN+CMD+DATA)
        """

        # Extra prevents negative rolloever
        CS = 10*256
        
        # Subtract for checksum
        for data in command:
            CS = CS - data

        #print(CS & 255)
        # Remove excess leading numbers above 255 in binary 01010011111 -> 10011111
        return [CS & 255]
        
    def set(self, updated_value : bytes) -> None:
        """
        Sets the new values for the element from the IO process

        Unpacks the result from a read() to get CO2, VOC, RH, Temp, PM25 on the specified Sensor
        
        Sets device status to True as data is being recieved and set
        """
        if not self._status:
            self.status = True
        self.frames_data_not_set = 0

        self.CO2 = struct.unpack('>H', updated_value[3:5])[0] # 0-5000ppm

        self.VOC  = struct.unpack('>H', updated_value[5:7])[0] # 0->3 3 being lots of VOC, 0 being no VOC

        RH_raw = struct.unpack('>H', updated_value[7:9])[0] # Percentage humidity (5->99%)

        self.RH = RH_raw/10

        temp_raw = struct.unpack('>H', updated_value[9:11])[0] #300 ~ 1,200 -> -20 ~ 70℃ -> Use linear interpolation

        self.temperature = (temp_raw - 500)/10

        self.PM_2_5 = struct.unpack('>H', updated_value[19:21])[0] #0 ~ 1,000ug/m^3
        

    def calibrate(self, calibration_value : int):
        """ Calibrates the CO2 Serial Device to the set value
        """

        calibration_value = int(round(calibration_value)) # The GUI Input Float gives a float, the device needs whole bytes

        if (calibration_value < 400) or (calibration_value > 1500):
            self.GUI_Framework.popup_message("The Valid Range of CO2 calibration is from 400-1500ppm only", "CO2 Meter Calibration Error:")
            self.printer('The ', self.name, " Valid Range of CO2 calibration is from 400-1500ppm only")
            self.logger.log(self.logger.ERROR, 'The ', self.name, " Valid Range of CO2 calibration is from 400-1500ppm only")
        
        else:
            byte_1 = int(calibration_value/256)
            byte_2 = calibration_value % 256

            command = [0x11, 0x03, 0x03, byte_1, byte_2]

            if self.bypass:
                updated_value = self.serial_write_read(command) # No result unless bypass
            else:
                self.write(command)
