#---------------------------------------------------------------------------------------------------
#  CODE INFORMATION
#---------------------------------------------------------------------------------------------------
#	Title: MP3 GUI				
#	Project:	MP3				
#	Version:	0
#	Description:    GUI and background procsses for the MP3 Power Plant Project
#
#	Notes:    
#
#	Author:	Thomas Beyer
#   Co-Authors: Eogene Cha, Agri Tahami		
#	Revision History:	1
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#	DEPENDENCIES
#---------------------------------------------------------------------------------------------------
# Located in requirements.txt
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Main Program
#---------------------------------------------------------------------------------------------------

if __name__ == '__main__': 
    # Only run in the main process and not others spawned during the main process
    import dearpygui.dearpygui as dpg
    
    dpg.create_context()

    #---------------------------------------------------------------------------------------------------
    #   Imports
    #---------------------------------------------------------------------------------------------------

    import time
    from labjack import ljm
    import numpy as np
    import serial
    import struct
    import crcmod
    from datetime import datetime
    import random
    import inspect
    import json
    import asyncio

    import logging
    from logging import Logger


    from multiprocessing import Process, Pipe, Queue
    from multiprocessing.connection import PipeConnection

    from collections import deque
    from typing import Any, Callable, Hashable
    import time

    #---------------------------------------------------------------------------------------------------
    #   Importing Local .py Files
    #---------------------------------------------------------------------------------------------------

    from utilities.log import ChildLogging
    from utilities.multiprocessing import MultiprocessPiping
    from utilities.settings import Settings as Setting
    from utilities.GUI_handler import GUIHandler

    #from resources.main.labjack_commander import LJCommands <- Depreciated class, replaced by LJCommandGUI
    from resources.main.logging_manager import LoggingManager
    from resources.main.process_manager import ProcessManager
    from resources.LabJack.PWM import LabJackPWM

    from resources.recording.recording import Recorder

    #---------------------------------------------------------------------------------------------------
    #   Importing Local .py Files Requiring the GUI context to be created first
    #---------------------------------------------------------------------------------------------------
    import constants
    import calculations
    import input_output
    import input_output_asyncio
    import logger

    from resources.GUI import GUI_constants
    from resources.GUI.GUI_element import GUIElement, GUIElementHandler
    from resources.GUI.GUI_communicator import GUICommunicator
    from resources.GUI.GUI_helper import GUIHelper

    from resources.GUI.GUI_base import GUIBase

    from resources.LabJack.AIN import LabJackAIN
    from resources.LabJack.DIO import LabJackDIO
    from resources.LabJack.PWM import LabJackPWM
    from resources.LabJack.thermocouple import Thermocouple
    from resources.GUI.elements.PID_w_GUI import PIDController

    from resources.GUI.elements.MAF import MAF
    from resources.GUI.elements.thermocouple_4_20mA import Thermocouple_4_20mA
    from resources.GUI.elements.gas_analyzer import GasAnalyzer
    from resources.GUI.elements.relay import Relay
    from resources.GUI.elements.throttle import Throttle
    from resources.GUI.elements.PD_motor import PDMotor

    from resources.GUI.elements.serial import SerialDevice
    from resources.GUI.elements.CO2_meter import CO2Meter
    from resources.GUI.elements.pressure_sensor import PressureSensor
    from resources.GUI.elements.MAF_controller import MAFController 

    from resources.GUI.elements.serial_com_w_GUI import SerialCommandGUI
    from resources.GUI.elements.labjack_com_w_GUI import LJCommandGUI

    #---------------------------------------------------------------------------------------------------
    #   Testing Flags
    #---------------------------------------------------------------------------------------------------

    # If not actually connected to the system change to True
    test_IO = False
    test_Cal = False
    test_Main = False

    # If want to use the asyncIO version of input_output.py
    use_asyncio = False

    #---------------------------------------------------------------------------------------------------
    #   Settings Loading / Saving Functions
    #---------------------------------------------------------------------------------------------------
    class Settings(Setting, constants.Settings.Main):
        pass

    #---------------------------------------------------------------------------------------------------
    #   Functions only the Main Program Needs
    #---------------------------------------------------------------------------------------------------

    def main_print(*args):
        print(Settings.PROCESS_NAME, datetime.now(), '\t', *args)

    main_lookup : constants.Types.LookupDict = {}

    #---------------------------------------------------------------------------------------------------
    #   Special Functions
    #---------------------------------------------------------------------------------------------------

    def on_close() -> None:
        """
        On close of the GUI terminate the other running processes
        """
        try:   #self.MultiprocessingPipe.setup_pipe_send(, self.handle, (self.DIO_register,), (self.DIO_datatype,), (self.DIO_value,))
            
            # Sets labjack back to Default Settings so it does not continue to output anything
            if not test_IO:
                if LJ_Commander._connection:
                    reset_register, reset_datatype = ljm.nameToAddress("IO_CONFIG_SET_CURRENT_TO_DEFAULT")
                    reset = 1 # 1 resets, 0 does not

                    MainToIOMultiprocessPipe.setup_pipe_send(constants.Commands.IO.LJ_WRITE, LJ_Commander._handle, (reset_register,), (reset_datatype,), (reset,))
                    
                    MainToIOMultiprocessPipe.setup_pipe_send(constants.Commands.IO.LJ_CLOSE, LJ_Commander._handle)
            
                for serial_connection in Serial_Commander.serial_to_read:
                    
                    MainToIOMultiprocessPipe.setup_pipe_send(constants.Commands.IO.SERIAL_CLOSE, serial_connection)

                # Actually Sends the pipe data
                MainToIOMultiprocessPipe.pipe.send(MainToIOMultiprocessPipe.pipe_data)
                MainToIOMultiprocessPipe.pipe_data = []

            IOProcess.close_process()
        except OSError:
            main_print('IO Process already closed')
            MainLog.log(logging.WARNING, 'IO Process already closed')
        try:
            CalProcess.close_process()
        except OSError:
            main_print('Cal Process already closed')
            MainLog.log(logging.WARNING, 'Cal Process already closed')
        try:
            GUIRecorder.enabled = False
        except OSError:
            main_print('Recording Process already closed')
        # Logger has to go last as the other processes log if they closed properly
        try:
            LoggerProcess.close_logger(restart=False)
        except OSError:
            main_print('Logger Process already closed')
        
    
    def close_process(name : str) -> None:
        """
        Closes an individual process at the request of the process itself, such as when the process crashes
        name is used to identify which process to close
        """
        process_to_close = None

        if name == constants.Settings.IO.PROCESS_NAME:
            process_to_close = IOProcess
        elif name == constants.Settings.Calculations.PROCESS_NAME:
            process_to_close = CalProcess
        
        if not isinstance(process_to_close, type(None)):
            try:
                process_to_close.close_process()
            except OSError:
                main_print(name + ' already closed')
                MainLog.log(logging.WARNING, name + ' already closed')
        else:
            main_print(name + ' does not exist, cannot close process')
            MainLog.log(logging.WARNING, 'Process :' + name + ' does not exist, cannot close process')

    def add_function_lookup_dict(main_lookup : constants.Types.LookupDict, key : int, value : Callable, default_args : tuple = ()):
        """
        Adds another entry to lookup dict for runtime class instantiations
        """
        main_lookup.update({key : (value, default_args)})

    def serial_lookup_dict(COM_port: str, command_to_execute : tuple[bytes, ...]):
        """
        This function is called when the command sent back from the multiprocessing pipe was a serial command, 
        The function then looks for the matching COM port in the serial lookup dict to send the updated values 
        to the correct place

        """
        #main_print("Command recieved: ", COM_port, command_to_execute)

        MainToIOMultiprocessPipe.execute_funcs([(COM_port, command_to_execute)], serial_lookup)

    def LJ_lookup_dict(command_to_execute : tuple[tuple[int, ...], tuple[int | float, ...]]):
        """
        This function is called when the command sent back from the multiprocessing pipe was a LJ command, 
        The function then looks for the matching LabJack register in the LJ lookup dict to send the updated values 
        to the correct place

        """
        
        commands = list(zip(command_to_execute[0], command_to_execute[1]))
        #print("Command to Execute for LJ_main_lookup: ", commands)
        MainToIOMultiprocessPipe.execute_funcs(commands, LJ_lookup)

    def handler_lookup_dict(command_to_execute : tuple[tuple[str, tuple[str, int | float]], ...]):
        """
        This function is called when the command sent back from the multiprocessing pipe was a handler command, 
        The function then looks for the matching name of the object to update in the handler lookup dict
        to send the updated values to the correct place

        """
        #print("Handler Command to Execute: ", command_to_execute)
        MainToCalMultiprocessPipe.execute_funcs([command_to_execute], handler_lookup)

    def popup_message(message : str, title : str = 'Error:'):
        """
        popup_error allows programs not running in main or that do not have a GUI Framework, to call the GUI Framework popup_error which informs the user
        of a error through a window they must achnowlege. Wrapper for GUIBase.GUI_Framework.popup_error().
        
        :param error_message: The message to popup to the user
        :type error_message: str
        :param title: The title of the message popup
        :type title: str
        """
        #Agri Code 
        level = "error" if "error" in title.lower() else "info"
        GUI.notify_user(f"{title} {message}", level, show_popup=False)
        #-------------
        GUI.GUI_Framework.popup_message(message, title)

    def filter_first_pipe_send():
        """
        filter_first_pipe_send removes problems due to loading the settings, such as COM Port 
        changes in settings resulting in non-open COM Ports closing
        """
        new_pipe_data = []

        for data in MainToIOMultiprocessPipe.pipe_data:
            # Check if a command with no args
            if isinstance(data, int):
                if data not in constants.Commands.FILTER_FIRST_SEND:
                    new_pipe_data.append(data)
            
            # Else if tuple then command is at index 0
            else:
                if data[0] not in constants.Commands.FILTER_FIRST_SEND: # pyright: ignore[reportIndexIssue]
                    new_pipe_data.append(data)

        MainToIOMultiprocessPipe.pipe_data = new_pipe_data


    def reassign_function_main_lookup(main_lookup : constants.Types.LookupDict):
        """
        Reassigns the LOOKUP_DICT when processs or pipes, restart due to crashes to update the references to the new objects
        """

        MainLog.lookup_assignment(main_lookup)
        MainToIOMultiprocessPipe.lookup_assignment(main_lookup)
        MainToCalMultiprocessPipe.lookup_assignment(main_lookup)

        serial_lookup : constants.Types.SerialLookupDict = {}
        LJ_lookup : constants.Types.LookupDict = {}
        handler_lookup : constants.Types.HandlerLookupDict = {}

        for element in GUI_Elements:
            if isinstance(element, SerialDevice):
                element.serial_assign_lookup_dict(serial_lookup)

            elif isinstance(element, GUIElementHandler):
                element.GUI_Handler.assign_lookup_dict(handler_lookup)
                
                if hasattr(element, 'LJ_assign_lookup_dict'):
                    element.LJ_assign_lookup_dict(LJ_lookup)
            else:
                # Regular GUI Elements have LJ and can have regular lookups
                element.LJ_assign_lookup_dict(LJ_lookup) 
                element.assign_lookup_dict(main_lookup) 

        main_lookup.update({
            constants.Commands.Special.PROCESS_CLOSE : (on_close, ()),
            constants.Commands.Special.INDIVIDUAL_PROCESS_CLOSE : (close_process, ()),
            constants.Commands.Special.ADD_FUNCTION_LOOKUP : (add_function_lookup_dict, ()),
            constants.Commands.IO.LJ_LOOKUP : (LJ_lookup_dict, ()),
            constants.Commands.IO.SERIAL_LOOKUP : (serial_lookup_dict, ()),
            constants.Commands.Calculation.HANDLER_LOOKUP : (handler_lookup_dict, ()),
            constants.Commands.Main.POPUP_MESSAGE : (popup_message, ()),
            constants.Commands.Main.SETTINGS_LOAD_WARNING : (lambda message: GUI.notify_user(message, "warning"), ()) #Agri Code
        })

        return main_lookup, LJ_lookup, serial_lookup, handler_lookup

    #---------------------------------------------------------------------------------------------------
    #   Logging
    #---------------------------------------------------------------------------------------------------
    
    LoggerProcess = LoggingManager(main_print)

    MainLog = ChildLogging(LoggerProcess.logging_queue, main_lookup, main_print)

    
    #---------------------------------------------------------------------------------------------------
    #   Processes
    #---------------------------------------------------------------------------------------------------

    if use_asyncio: # Not working and might not bring much benefit IO loop is already pretty fast
        IO_process_loop = input_output_asyncio.IO_process_loop
    else:
        IO_process_loop = input_output.IO_process_loop

    # Make another pipe from IO to Cal process, so they can communicate outside of main for time sensitive things like fast PID Control
    #IOPipeToCal, CalPipeToIO = Pipe() # Didnt end up being any better, but leaving if it ever becomes the case

    CalProcess = ProcessManager(constants.Settings.Calculations.PROCESS_NAME, calculations.cal_process_loop, main_print, MainLog, (LoggerProcess.logging_queue, test_Cal)) #, CalPipeToIO
    MainToCalMultiprocessPipe = MultiprocessPiping('Cal Parent Pipe', CalProcess.pipe_parent, main_lookup, MainLog, main_print)

    IOProcess = ProcessManager(constants.Settings.IO.PROCESS_NAME, IO_process_loop, main_print, MainLog, (LoggerProcess.logging_queue, test_IO)) #, IOPipeToCal
    MainToIOMultiprocessPipe = MultiprocessPiping('IO Parent Pipe', IOProcess.pipe_parent, main_lookup, MainLog, main_print)
    
    #---------------------------------------------------------------------------------------------------
    #   Settings
    #---------------------------------------------------------------------------------------------------

    #LJ = LJCommands(main_lookup, MainToIOMultiprocessPipe)

    # Need to tell the logger process, what pipes to send the stop/start logging command to
    LoggerProcess.define_process_pipes([MainToIOMultiprocessPipe, MainToCalMultiprocessPipe])

    #---------------------------------------------------------------------------------------------------
    #   Global Constants and Variables
    #---------------------------------------------------------------------------------------------------

    run_once = True 

    update_rate = 60

    GUI_readout_update_rate = 10
    GUI_readout_sample_last = 0

    record_last = 0

    GUI_sample_last = 0
    GUI_plot_update_rate = 30
    GUI_plot_sample_last = 0

    sample_last = 0

    t_start = (time.time() // (1/GUI_plot_update_rate)) / GUI_plot_update_rate # Round the start time to a multiple of the update rate and the GUI_plot_rate
    #print("Time now", time.time(), "Rounded Sample Time: ", t_start)

    # Window Size
    width = 1920
    height = 1080

    #---------------------------------------------------------------------------------------------------
    #   Sensors and GUI Elements
    #---------------------------------------------------------------------------------------------------
    
    # Temporarily define the first LJ as Handle = 1, will be updated when inputoutput.py sends the real handle back
    LJ_old_handles = [1]
    # When have more than 1 LabJack have another handle temp value, so just add it to the list

    #GUI_fake_element = GUIElement('test0', t_start, None, None, print, test=test_Main)  # pyright: ignore[reportArgumentType]
    
    MAF_Sensor = MAF('MAF', LJ_old_handles[0], 0, t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(160, 100))
    
    Gas_Analyzer = GasAnalyzer('Gas Analyzer', LJ_old_handles[0], (7, 6, 5), t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(735, 460))

    Throttle_Controller = Throttle('Throttle', LJ_old_handles[0], 1, 7, t_start, MainToIOMultiprocessPipe, MainToCalMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(310, 10))

    PD_Motor_Controller = PDMotor('PD Motor', LJ_old_handles[0], (6, 4, 5), "11001111", t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(475, 10))

    Blower_Relay = Relay('Blower Relay', LJ_old_handles[0], 3, 'Output', t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(640, 225))

    Reactor_Thermocouple = Thermocouple('Reactor TC', LJ_old_handles[0], 2, t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(920, 262))
    Pre_HX_Thermocouple = Thermocouple_4_20mA('Pre-HX TC', 473, LJ_old_handles[0], 4, t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(410, 420))
    Post_HX_Thermocouple = Thermocouple('Post-HX TC', LJ_old_handles[0], 3, t_start, MainToIOMultiprocessPipe, MainLog, main_print, test=test_Main, pos=(570, 420))
    
    # Note on Device Manager Pressure Sensors show up as USB-Serial CH340, CO2 Meters are USB Serial Port
    Atmospheric_CO2 = CO2Meter('Atm CO2', 'COM3', t_start, MainToIOMultiprocessPipe, MainLog, main_print, num_CS=1, test=test_Main, pos=(10, 10))
    Reactor_CO2 = CO2Meter('Reactor CO2', 'COM8', t_start, MainToIOMultiprocessPipe, MainLog, main_print, num_CS=1, test=test_Main, pos=(920, 415)) 

    Post_Filter_Pressure = PressureSensor('Pre-F Pres', 'COM5', t_start, MainToIOMultiprocessPipe, MainLog, main_print, device_number=1, num_CS=2, test=test_Main, pos=(90, 450))
    Pre_Filter_Pressure = PressureSensor('Post-F Pres', 'COM6', t_start, MainToIOMultiprocessPipe, MainLog, main_print, device_number=2, num_CS=2, test=test_Main, pos=(245, 450)) #change device number back to 2 if its wrong

    #MAF_Controller = MAFController('MAF Ctrl', 'COM', t_start, MainToIOMultiprocessPipe, MainLog, main_print, device_number=1, num_CS=2, COM_baudrate=19200, COM_parity=serial.PARITY_EVEN, test=test_Main, pos=(400, 450))
    Serial_Commander = SerialCommandGUI(t_start, MainToIOMultiprocessPipe, MainLog, main_print)

    GUI_Elements : list[GUIElement] = [MAF_Sensor,
                                        Gas_Analyzer,
                                        Blower_Relay,
                                        Throttle_Controller,
                                        PD_Motor_Controller,
                                        Pre_HX_Thermocouple,
                                        Post_HX_Thermocouple,
                                        Reactor_Thermocouple,
                                        Atmospheric_CO2,
                                        Reactor_CO2,
                                        Post_Filter_Pressure,
                                        Pre_Filter_Pressure,
                                        #MAF_Controller,
                                        Serial_Commander]

    # This includes the GUI Elements which are part of other GUI Elements!
    GUI_Elements_Extended : list[GUIElement] = GUI_Elements + [Gas_Analyzer.NOX_AIN, 
                                                                Gas_Analyzer.O2_AIN,
                                                                Gas_Analyzer.CO_AIN,
                                                                Throttle_Controller.TPS,
                                                                Throttle_Controller.PWM,
                                                                PD_Motor_Controller.PWM,
                                                                PD_Motor_Controller.ENA,
                                                                PD_Motor_Controller.DIR,]
    
    #---------------------------------------------------------------------------------------------------
    #   Special Inits that require Others
    #---------------------------------------------------------------------------------------------------
    
    # Need to initialize after since it required GUI_Elements_Extended to assign the DIO reads correctly using the DIO Multi Read
    LJ_Commander = LJCommandGUI(t_start, GUI_Elements_Extended, MainToIOMultiprocessPipe, MainLog, main_print)
    # Add LJ_Commander to the lists itself
    GUI_Elements.append(LJ_Commander)
    GUI_Elements_Extended.insert(13, LJ_Commander) # Insert it here so it appears at near SerialCommander in the status window

    # Non GUI Initialization
    GUI_Element_Dict : dict[str, GUIElement] = {element.name : element for element in GUI_Elements}

    GUIRecorder = Recorder(GUI_Element_Dict, t_start, 1, MainLog, main_print, (LoggerProcess.logging_queue,))

    GUI_Elements.append(GUIRecorder)
    GUI_Element_Dict.update({GUIRecorder.name : GUIRecorder})

    GUI = GUIBase(GUI_Element_Dict, GUI_Elements_Extended, t_start, MainLog, main_print, window_width=width, window_height=height, readout_update_rate=GUI_readout_update_rate)

    #---------------------------------------------------------------------------------------------------
    #   Settings Defitiions
    #---------------------------------------------------------------------------------------------------

    Setting_Elements : dict[str, GUIElement | GUICommunicator | GUIHelper] = {key : value for key, value in GUI_Element_Dict.items()} 
    Setting_Elements.update({GUI.name : GUI})

    MainSettings = Settings(Setting_Elements, MainLog, main_print)

    # Needed to give GUI settings, since they both need each other, also the other inits here are not really related to the GUI itself, so split it into 2
    GUI.post_init_def_settings(MainSettings, GUIRecorder, LoggerProcess, MainToIOMultiprocessPipe, MainToCalMultiprocessPipe)

    # Get the lookup dicts to use when looking up recieved commands what functions to run
    main_lookup, LJ_lookup, serial_lookup, handler_lookup = reassign_function_main_lookup(main_lookup)

    #---------------------------------------------------------------------------------------------------
    #   Build the GUI
    #---------------------------------------------------------------------------------------------------

    dpg.setup_dearpygui()
    dpg.create_viewport(title="PMR Metal Reactor Control System", width=width, height=height, small_icon=r"assets\images\PMR_logo.ico", large_icon=r"assets\images\PMR_logo.ico")
    dpg.set_viewport_decorated(True)

    # Actually build the GUI
    with dpg.window(label="PMR Metal Reactor Control System", width=width, height=height, tag="Primary Window") as primary_window:
        GUI.build(primary_window)
    
    #---------------------------------------------------------------------------------------------------
    #   Load the Settings and Initialize the Pipe
    #---------------------------------------------------------------------------------------------------

    # if loading settings then can forget the initialization commands in the inits, since they will be resent when loading in
    MainToIOMultiprocessPipe.pipe_data = []

    # Must be the first command to be sent to IO, otherwise things may try write to a LJ that is not open yet
    LJ_Commander.LJ_open()

    #Agri code change
    # Load the last run settigs
    #MainSettings.load_settings()
    # Load the last run settigs
    startup_settings_warning = MainSettings.load_settings()
    #---------------------------------------------------------------------------------------------------
    #   Sensors Initial Add Reads for Autoread and Other things that Run Once for Intialization
    #---------------------------------------------------------------------------------------------------

    for element in GUI_Elements:
        element.add_read()

    # Enable Autoread
    #LJ.IO_LabJack_enable_autoread(True, 60)
    LJ_Commander._autoread = True

    # Remove certain commands from running first time sent, like close commands, since nothing is open yet
    filter_first_pipe_send()

    #---------------------------------------------------------------------------------------------------
    #   Setup DPG Window and Main Loop
    #---------------------------------------------------------------------------------------------------

    # DPG setup
    dpg.set_primary_window(primary_window, True) 
    dpg.maximize_viewport()
    dpg.show_viewport()
    dpg.set_exit_callback(on_close)

    dpg.render_dearpygui_frame()
    #agri code
    if startup_settings_warning:
        GUI.notify_user(startup_settings_warning, "warning")

    while dpg.is_dearpygui_running():
        
        # Get the data from the pipes to see what the IO and Cal processes want the main program to do and execute those functions
        if MainToIOMultiprocessPipe.pipe_open:
            IO_execution_list = MainToIOMultiprocessPipe.dump_pipe()
            if len(IO_execution_list):
                #main_print('IO execution list', IO_execution_list)
                MainToIOMultiprocessPipe.execute_funcs(IO_execution_list)
                # If we recieve an update from the IO Process then we can send an update to the Cal process since we got new values
                Throttle_Controller.GUI_Handler.send_object_updates()

        # Send off Calculation data, since it all comes from IO process and main, which is handled by the execute_funcs
        if len(MainToCalMultiprocessPipe.pipe_data):
            #print("Sent to Cal:", MainToCalMultiprocessPipe.pipe_data)
            MainToCalMultiprocessPipe.pipe.send(MainToCalMultiprocessPipe.pipe_data)
            MainToCalMultiprocessPipe.pipe_data = []
        
        # Right now recorder sends nothing back to main so no need to check
        '''
        # Check if there is anything coming back from the GUI_Recorder
        if GUIRecorder.enabled and GUIRecorder.MultiprocessingPipe.pipe_open:
            rec_execution_list = GUIRecorder.MultiprocessingPipe.dump_pipe()
            GUIRecorder.MultiprocessingPipe.execute_funcs(rec_execution_list)
        '''

        # Send updates to Recording Process to record GUI
        if GUIRecorder.enabled and time.time() > (record_last + 1/GUIRecorder.recording_rate):
            GUIRecorder.send_data_to_record()
            record_last = time.time()
        
        if GUIRecorder.enabled and len(GUIRecorder.MultiprocessingPipe.pipe_data):
            GUIRecorder.MultiprocessingPipe.pipe.send(GUIRecorder.MultiprocessingPipe.pipe_data)
            GUIRecorder.MultiprocessingPipe.pipe_data = []

        # Update Plots on seperate timer ususally 30fps is enough, but depends on if long or short plot sizes are desired
        if time.time() // (1/GUI_plot_update_rate) > GUI_plot_sample_last:
            for element in GUI_Elements:
                element.update_GUI_plots(GUI_plot_update_rate)

            GUI.update_GUI_plots(GUI_plot_update_rate)
            GUI_plot_sample_last = time.time() // (1/GUI_plot_update_rate)
        
        # Update Readouts on seperate timer If readout is changing faster than 10Hz cant really read it anyways
        if time.time() // (1/GUI_readout_update_rate) > GUI_readout_sample_last:
            for element in GUI_Elements:
                element.update_GUI_readouts()

            GUI.update_limit_alerts()
            GUI.update_GUI_readouts()
            GUI_readout_sample_last = time.time() // (1/GUI_readout_update_rate)
        
        # Actually render the GUI at the desired rate for the new Plot and Readout updates
        if time.time() // (1/update_rate) > sample_last:
            dpg.render_dearpygui_frame()
            sample_last = time.time() // (1/update_rate)
            #time.sleep(1/update_rate - (time.time() % (1/update_rate)))

        # Get updates back from Calculation, to send off to IO
        if MainToCalMultiprocessPipe.pipe_open:
            cal_execution_list = MainToCalMultiprocessPipe.dump_pipe()
            #if len(cal_execution_list):
                #main_print('Cal execution list', cal_execution_list)
            MainToCalMultiprocessPipe.execute_funcs(cal_execution_list)

        # Send off updates to IO from main and calculation
        if len(MainToIOMultiprocessPipe.pipe_data):
            #print("Sent to Cal:", MainToCalMultiprocessPipe.pipe_data)
            MainToIOMultiprocessPipe.pipe.send(MainToIOMultiprocessPipe.pipe_data)
            MainToIOMultiprocessPipe.pipe_data = []

        # Restart the Processes if they are not open, such as if they failed and crashed or the user reset them
        '''
        if not IOProcess.pipe_open: 
            main_lookup : constants.Types.LookupDict = {}

            IOProcess = ProcessManager(constants.Settings.IO.PROCESS_NAME, input_output.IO_process_loop, main_print, MainLog, (LoggerProcess.logging_queue, test_IO))
            MainToIOMultiprocessPipe = MultiprocessPiping('IO Parent Pipe', IOProcess.pipe_parent, main_lookup, MainLog, main_print)
            
            (main_lookup, LJ_lookup, serial_lookup, handler_lookup) = reassign_function_main_lookup(main_lookup)

        if not CalProcess.pipe_open: 
            # Restart process if it got closed
            main_lookup : constants.Types.LookupDict = {}

            CalProcess = ProcessManager(constants.Settings.Calculations.PROCESS_NAME, calculations.cal_process_loop, main_print, MainLog, (LoggerProcess.logging_queue, test_IO))
            MainToCalMultiprocessPipe = MultiprocessPiping('Cal Parent Pipe', CalProcess.pipe_parent, main_lookup, MainLog, main_print)
            
            (main_lookup, LJ_lookup, serial_lookup, handler_lookup) = reassign_function_main_lookup(main_lookup)


        #main_print('Freq between loops: ', 1/(time.time() - t_last), 'Percent Sleeping: ', (1/update_rate - (time.time() % (1/update_rate)))/(1/update_rate) *100)
        #t_last = time.time()
        #time.sleep(1/update_rate - (time.time() % (1/update_rate)))
        #dpg.stop_dearpygui()
        '''
    dpg.destroy_context()

    #MainSettings.save_settings()
