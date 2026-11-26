#---------------------------------------------------------------------------------------------------
# constants
# constants used in the main.py program, excluding the GUI constants as they require
# that the dpg.create_context() is created before execution
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# LabJack Library
from labjack import ljm	
import serial

from typing import Callable

from collections import deque

#---------------------------------------------------------------------------------------------------
# Types
#---------------------------------------------------------------------------------------------------

class Types:
	LookupDict = dict[int, tuple[Callable, tuple]]
	"""Format: dict(command_int, tuple(function to call when command_int is sent, arguments for the function)"""
	
	SerialLookupDict = dict[str, tuple[Callable, tuple]]
	"""Format: dict(command_int, tuple(function to call when command_int is sent, arguments for the function)"""

	HandlerLookupDict = dict[str, tuple[Callable, tuple]]
	"""Format: dict(command_int, tuple(function to call when command_int is sent, arguments for the function)"""

	TagDict = dict[str, str]
	"""TagDict = dict[str, str] Format: dict[representation name, acutal tag name] """

	AlertDict = dict[str, bool]
	"""Format: dict[attribute str, whether to alert for it or not]"""

	SeriesDataDict = dict[str, tuple[str, str, str, deque[float], deque[float]]]
	"""Format: dict[series name : tuple(attribute name for value to be used, y axis label, unit, data for each series -> deque[x data], deque[y data])"""

	SERIESDATADICT_Y_DATA = 4
	SERIESDATADICT_X_DATA = 3
	SERIESDATADICT_Y_AXIS_UNIT = 2
	SERIESDATADICT_Y_AXIS_LABEL = 1
	SERIESDATADICT_ATTRIBUTE = 0

	PlotDataDict = dict[str, SeriesDataDict]
	"""Format: dict[plot tab label : series dict"""

	LimitDataDict = dict[str, tuple[bool, tuple[float, float] | None]]
	"""Format: dict[attribute name IE the name of the thing to apply the limit to, tuple[limit_enable, tuple[lower limit, upper limit] or None for no limits]]"""

	ReadoutsDict = dict[str, tuple[str, str, str, str, str, tuple]]
	"""Format: dict[attribute name IE the name of the thing this text belong to, tuple[Descriptor to describe the readout in the GUI (HX Thermocouple), Description to display when hovering over it (The temeprature of the Heat Exchanger Thermocouple), Unit description (Temperature pressure etc..), Unit to display (C, kPa, GPM), type of readout see below, tuple[config options for the type of readout]]]

	Registered Types of readouts:
		Outputs:
			Analog: float output of any value, config: (float format,) Ex: '%.1f'
			Digital: 1 or 0 output, config: (On/Off), (Enabled/Disabled), etc.. (Text when true/text when false) blank for deafult type

		Inputs:
			Button: button with only 2 options, config: (On/Off), (Enabled/Disabled), etc.. (Text when true/text when false) blank for deafult type
			Drag Float: Draggable Float or double click to enter a float, config: (float format, min value, max value, speed of drag)
			Drag Int: Draggable Int or double click to enter a int, config: (min value, max value, speed of drag)
			Combo: Select from a set of pre-determined values, config: (combo options {as a tuple of values}, default value)
			Input Text: Input any text desired, config: (hint {When no text entered has a suggestion})
			Input Int: Input any int desired, config: ()
			Input Float: Input any float desired, config: (float format)

	"""
	READOUTSDICT_CONFIG = 5
	READOUTSDICT_TYPE = 4
	READOUTSDICT_UNIT = 3
	READOUTSDICT_UNIT_DESCRIPTOR = 2
	READOUTSDICT_HOVER = 1
	READOUTSDICT_DESCRIPTOR = 0
#---------------------------------------------------------------------------------------------------
#	Settings
#---------------------------------------------------------------------------------------------------

class Settings:
	DEBUG : bool = True # Enables Debugging messages to be stored in the logs, else only errors are logged
	LOGGING : bool  = True # Enables / Disables Logging
	NAME : str = "Settings"

	class Main:
		PROCESS_NAME : str  = 'Main Process'
		JSON_LOC : str  = r'settings\json\main_settings.json'
		JSON_LOC_DEFAULT : str  = r'settings\json\main_settings_default.json'

		class GUIBase:
			pass

		class Recorder:
			recording_rate : int = 2
	
	class IO:
		# Settings that should not be changed (CONSTANTS)
		PROCESS_NAME : str = 'IO Process'
		JSON_LOC : str  = r'settings\json\io_settings.json'
		JSON_LOC_DEFAULT : str  = r'settings\json\io_settings_default.json'

		# Settings that can be changed, these are just the factory reset defaults
		class GUIElement:
			pass
		
		class GUICommunicator:
			pass
		
		class GUIHelper:
			pass

		class LabJack:
			CLOCK_DVISORS = [1, 2, 4, 8, 16, 32, 64, 256] # Valid Clock Divider settings
			CLOCK_SPEED = 100*10**6 # 100MHz Clock

		class AIN:
			handle : int = 0
			AIN_number : int = 0
			AIN_name = "AIN" + str(AIN_number)
			limits : Types.LimitDataDict = {}
			AIN_register, AIN_datatype = ljm.nameToAddress(AIN_name)
		
		class DIO:
			handle : int = 0
			DIO_value : int = 0
			DIO_number : int = 0
			DIO_type : str = "FIO"
			DIO_name = DIO_type + str(DIO_number)
			DIO_register, DIO_datatype = ljm.nameToAddress(DIO_name)
			limits : Types.LimitDataDict = {}

		class Thermocouple:
			handle : int = 0
			AIN_number : int = 0
			AIN_name = "AIN" + str(AIN_number)
			AIN_register, AIN_datatype = ljm.nameToAddress(AIN_name)
			range : float = 0.075 # Sets the resolution of the AIN for the thermocouple for better accuracy
			ef_index : int = 22 # Specifys Type of thermocouple (K Default)
			ef_config_a : int = 1 # Specifies Reading in C
			ef_config_b : int = 60052 # CJC reading address
			ef_config_d : float = 1.0 # CJC slope
			ef_config_e : float = 0.0 # CJC Offset
			limits : Types.LimitDataDict = {}

		class PWM:
			handle : int = 0
			DIO_value : int = 0
			DIO_number : int = 0
			DIO_type : str = "FIO"
			DIO_name = DIO_type + str(DIO_number)
			DIO_register, DIO_datatype = ljm.nameToAddress(DIO_name)
			CLOCK_SOURCE : int = 0
			frequency : int | float = 0
			duty_cycle : int | float = 0
			limits : Types.LimitDataDict = {}

		class GasAnalyzer:
			handle_O2 : int = 0
			handle_CO : int = 0
			handle_NOX : int = 0
			AIN_number_O2 : int = 7
			AIN_number_CO : int = 6
			AIN_number_NOX : int = 5
			limits : Types.LimitDataDict = {}
		
		class MAF:
			handle : int = 0
			AIN_number : int = 0
			AIN_name = "AIN" + str(AIN_number)
			AIN_register, AIN_datatype = ljm.nameToAddress(AIN_name)
			limits : Types.LimitDataDict = {}

		class PDMotor:
			handle_PWM : int = 0
			handle_ENA : int = 0
			handle_DIR : int = 0
			DIO_number_PWM : int = 6
			DIO_number_ENA : int = 5
			DIO_number_DIR : int = 4
			DIO_type_PWM : str = "FIO"
			DIO_type_ENA : str = "FIO"
			DIO_type_DIR : str = "FIO"

			CLOCK_SOURCE_PWM : int = 1
			
			MAX_RPM : int | float =  1000
			CURRENT_MAX : int | float =  4
			
			PPR_LUT : dict[int, float] = { # (Pulse Per Revolution)
				0b1111: 200,
				0b0111: 400,
				0b1011: 800,
				0b0011: 1600,
				0b1101: 3200,
				0b0101: 6400,
				0b1001: 12800,
				0b0001: 25600,
				0b1110: 1000,
				0b0110: 2000,
				0b1010: 4000,
				0b0010: 5000,
				0b1100: 8000,
				0b0100: 10000,
				0b1000: 20000,
				0b0000: 25000,
			}
			
			current_LUT : dict[int, tuple[float, float]] = { # (Peak Current, RMS Current)
				0b111: (1, 0.71),
				0b011: (1.46, 1.04),
				0b101: (1.91, 1.36),
				0b001: (2.37, 1.69),
				0b110: (2.84, 2.03),
				0b010: (3.31, 2.36),
				0b100: (3.76, 2.69),
				0b000: (4.5, 3.2),
			}

			switch_state = 11001111

			frequency_PWM : int | float = 0
			duty_cycle_PWM : int | float = 0

			DIO_value_ENA : int = 0
			DIO_value_DIR : int = 0

			RPM : int | float = 0

			limits : Types.LimitDataDict = {}
			
		class PID:
			setpoint : int | float = 0
			kp : int | float = 0
			ki : int | float = 0
			kd : int | float = 0
			frequency : int | float = 0
			enabled : bool = False
			limits : Types.LimitDataDict = {}
	
		class Serial:
			COM_port : str = 'COM0'
			device_number : int = 0
			num_CS : int = 1
			COM_baudrate : int = 9600
			COM_parity : str = serial.PARITY_NONE
			COM_bytesize : int = serial.EIGHTBITS
			COM_stopbits : int = serial.STOPBITS_ONE
			timeout : int = 1
			limits : Types.LimitDataDict = {}

		class Throttle:
			handle_PWM : int = 0
			DIO_number_PWM : int = 7
			DIO_type_PWM : str = "FIO"
			CLOCK_SOURCE_PWM : int = 0
			
			handle_TPS : int = 0
			AIN_number_TPS : int = 1

			limits : Types.LimitDataDict = {}

			frequency_PWM : int = 20000
			
			kp : int | float = 100
			ki : int | float = 0
			kd : int | float = 20
			frequency : int | float = 20
			setpoint : int | float = 0
			enabled : bool = False
			
		class LJCommand:
			handle : int = 0
			#open : bool = False # Disabled since dont need to load the connected state from settings want it set properly
			autoread : bool = True
			autoread_freq : float = 60
			#registers_to_read : list[int] = [] # Cant use since we dont want to read from a LJ Register that is not initialized properly from an __init__
			#registers_to_read_datatypes : list[int] = []

		class SerialCommand:
			autoread : bool = True
			autoread_freq : float = 60
			#serial_to_read : list[str] = [] # Cant use since we dont want to read from a COM port that does not exist from saved settings
			

	class Calculations:
		PROCESS_NAME : str = 'Calculation Process'
		JSON_LOC : str = r'settings\json\calculation_settings.json'
		JSON_LOC_DEFAULT : str = r'settings\json\calculation_settings_default.json'

		class PIDController:
			setpoint : float | int = 0
			kp : float | int = 10
			ki : float | int = 1
			kd : float | int = 5
			PID_freq : float | int = 20

	class Logger:
		PROCESS_NAME : str = 'Logger Process'
		JSON_LOC : str = r'settings\json\logger_settings.json'
		LOG_LOC : str = r'logs'

	class Recording:
		PROCESS_NAME : str = 'Recording Process'
		JSON_LOC : str = r'settings\json\recording_settings.json'
		FILE_LOC : str = r'recordings'
		
#---------------------------------------------------------------------------------------------------
#	DICTIONARY TRANSLATIONS FOR MULTIPROCESSING
#---------------------------------------------------------------------------------------------------

class Commands:
	
	class Main:
		# 1000 Series commands are main commands
		# 1XX = Info / Error Commands
		POPUP_MESSAGE : int = 1100
		#agri code
		SETTINGS_LOAD_WARNING: int = 1101
		

	# 2000 Series commands are IO loop commands
	class IO:
		# 000 = Special
		CHANNEL_TO_IO: int = 2001 # Channels the command sent to main to IO right away

		# 2XX = LabJack Output Commands

		# 3XX = LabJack Special Commands

		LJ_ADD_READ : int = 2300
		LJ_READ : int = 2301
		LJ_HANDLE : int = 2302 
		LJ_AUTOREAD : int = 2303 
		LJ_WRITE : int = 2304
		LJ_READ_RATE : int = 2305
		LJ_REMOVE_READ : int = 2306

		LJ_CLOSE : int = 2307
		LJ_OPEN : int = 2308
		LJ_CONNECTED : int = 2309

		LJ_LOOKUP : int = 2399

		# 5XX = Serial Commands
		SERIAL_INIT : int = 2500 # Start a Serial Connection to the COM Port
		SERIAL_CLOSE : int = 2501 # Close a Serial Connection to the COM Port

		SERIAL_WRITE : int = 2502 # Write/Read Serial (Use match=True)
		SERIAL_READ : int = 2503 # Write/Read Serial (Use match=False)

		SERIAL_ADD_READ : int = 2504 # Write/Read Serial in READ format but automatically do it no need to recieve READ command

		SERIAL_AUTOREAD : int = 2505 # Enables Autoread on the specified serial ports
		SERIAL_READ_RATE : int = 2506 # Changes the read rate of the autoread

		SERIAL_LOOKUP : int = 2599 # Tells main program to use serial lookup dict

	class Calculation:
		# 3000 Series commands are Calculation loop commands
		# 000 = Special
		CHANNEL_TO_CAL: int = 3001 # Channels the command sent to main to IO rigjt away
		
		HANDLER_LOOKUP : int = 3002 # Tells the main and calculation program that an update for an element existing in both the calculation and main process is sent

		# 1XX = PID

	class Recording:
		# 4000 Series commands are Recording loop commands
		# 00X = Start / Stop Commands
		RECORD : int = 4000

	class Settings:
		SETTINGS_LOAD : int = 5000 # Tells the program to run load_settings() on its settings instance
		SETTINGS_LOAD_DEFAULT : int = 5001 # Tells the program to run load_settings() on its settings instance with the default settings
		SETTINGS_LOAD_CUSTOM : int = 5002 # Tells the program to run load_settings() on its settings instance with the custom settings path provided after
		SETTINGS_SAVE : int = 5003 # Tells the program to run save_settings() on its settings instance
		SETTINGS_SAVE_AS : int = 5004 # Tells the program to run save_settings() on its settings instance at the custom directory provided

	class Special:
		# 9000 Series are Special Commands, such as closing the process
		PROCESS_CLOSE : int = 9999 # Close Processes
		INDIVIDUAL_PROCESS_CLOSE : int = 9998 # Used to only close a single process
		
		ADD_FUNCTION_LOOKUP : int = 9997 # Used to add a key, value to the LOOKUP_DICT for class instantiations where there can be more than one, a uuid is used to ensure no int conflicts in the key

	class Logger:
		LOGGER_CLOSE : None = None
		LOGGER_ENABLE : int = 10000
		LOGGER_DISABLE : int = 10001

	# If there are duplicates of these commands then they can be removed, since only the latest value matters
	#DUPLICATES = (IO.LJ_WRITE, IO.LJ_READ, IO.SERIAL_WRITE, IO.SERIAL_READ)
	LJ_DUPLICATES = (IO.LJ_WRITE, IO.LJ_READ)
	#SERIAL_DUPLICATES = (IO.SERIAL_WRITE, IO.SERIAL_READ)

	# Commands to filter on first send to any process
	FILTER_FIRST_SEND = (IO.SERIAL_CLOSE, IO.LJ_CLOSE)
