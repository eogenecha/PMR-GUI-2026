#---------------------------------------------------------------------------------------------------
#   input_output.py contains all functions to do with communication in and out of the GUI
#   This includes the LabJack and all Serial communication
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from __future__ import annotations

from typing import Callable, TYPE_CHECKING

# Module Imports
from multiprocessing.connection import PipeConnection
from multiprocessing import Queue

import logging

from typing import Callable, Any, Hashable

import asyncio
from labjack import ljm

from datetime import datetime
import time
import random

# Local Imports

import constants

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from utilities.settings import Settings as Setting # Something wrong here

from resources.inputoutput.labjack_commander import LJCommand
from resources.inputoutput.serial_commander import SerialCommand

if TYPE_CHECKING:
    from resources.GUI.GUI_element import GUIElement
    from resources.GUI.GUI_communicator import GUICommunicator
    from resources.GUI.GUI_helper import GUIHelper

class Settings(constants.Settings.IO, Setting):
    pass


def IO_process_loop(MainPipe: PipeConnection, logging_queue: Queue, test : bool = False) -> None: #, CalPipe : PipeConnection

    #---------------------------------------------------------------------------------------------------
    #   Global Functions
    #---------------------------------------------------------------------------------------------------

    def IO_print(*args : Any) -> None:
        print(Settings.PROCESS_NAME, datetime.now(), '\t', *args)
    
    def reassign_function_IO_lookup(lookup : constants.Types.LookupDict):
        """
        Reassigns the LOOKUP_DICT when processs or pipes, restart due to crashes to update the references to the new objects
        """

        IOLog.lookup_assignment(lookup)
        IOToMainMultiprocessPipe.lookup_assignment(lookup)

        LJ.lookup_assignment(lookup)
        Serial.lookup_assignment(lookup)

        lookup.update({
            constants.Commands.Settings.SETTINGS_LOAD : (IOSettings.load_settings, ()),
            constants.Commands.Settings.SETTINGS_SAVE : (IOSettings.save_settings, ()),
            constants.Commands.Settings.SETTINGS_LOAD_DEFAULT : (IOSettings.load_settings, (None, True)),
            constants.Commands.Settings.SETTINGS_LOAD_CUSTOM : (IOSettings.load_settings, ()),
            constants.Commands.Settings.SETTINGS_SAVE_AS : (IOSettings.save_settings, ()),
        })

        return lookup

    #---------------------------------------------------------------------------------------------------
    #   Lookup Dictionary for Sent int to Function Call
    #---------------------------------------------------------------------------------------------------

    LOOKUP_DICT : constants.Types.LookupDict = {} # Format: int : [function, args]

    #---------------------------------------------------------------------------------------------------
    #   Logging
    #---------------------------------------------------------------------------------------------------
    
    IOLog = ChildLogging(logging_queue, LOOKUP_DICT, IO_print)
    
    #---------------------------------------------------------------------------------------------------
    #   Global Class Instances
    #---------------------------------------------------------------------------------------------------

    IOToMainMultiprocessPipe = MultiprocessPiping('IO Child Pipe', MainPipe, LOOKUP_DICT, IOLog, IO_print)

    #IOToCalMultiprocessPipe = MultiprocessPiping('IO to Cal Pipe', CalPipe, LOOKUP_DICT, IOLog, IO_print) # Can add this back if ever need communication between IO and Calculation

    LJ = LJCommand(LOOKUP_DICT, IOToMainMultiprocessPipe, IOLog, IO_print, test)

    Serial = SerialCommand(LOOKUP_DICT, IOToMainMultiprocessPipe, IOLog, IO_print, test)

    IO_Elements : dict[str, GUIElement | GUICommunicator | GUIHelper] = {LJ.name : LJ, Serial.name : Serial}

    IOSettings = Settings(IO_Elements, IOLog, IO_print)

    IOSettings.load_settings()
    
    LOOKUP_DICT = reassign_function_IO_lookup(LOOKUP_DICT)

    #---------------------------------------------------------------------------------------------------
    #   Global Variables and Constants
    #---------------------------------------------------------------------------------------------------
    
    t_delay = 1

    # Need this because we cannot autoread from the LJ unless we have initialized it properly
    # We need to wait untill main sends the LJ setup commands from each of the GUI Elements
    got_main_init = False 
    
    t_start = time.time()
    update_rate = 60

    # Track whether we need to read or not depending on if we wrote data out the serial ports
    read_serial_writes = False 
    # Amount of time as a percentage of the update frequency to wait untill reading a written serial
    read_delay_from_write = 0.8 * 1/Serial.autoread_freq

    #---------------------------------------------------------------------------------------------------
    #   Main Loop
    #---------------------------------------------------------------------------------------------------

    IOLog.log(logging.INFO, "IO Process Started!")
    # Send the Handle to main so it knows what it is

    while IOToMainMultiprocessPipe.pipe_open:
        # Do all the serial writes first, so that they are given time to respond by the end of the loop
        # Check both the frequency and if not testing and that autoread is enabled, and check we read the writes from last loop, before sending new writes
        if got_main_init and not test and Serial.autoread and read_serial_writes and (time.time() - Serial.autoread_t_last) > 1/Serial.autoread_freq:
            #time_start = time.perf_counter()

            # Clear the read buffer if there were any misreads last time there was a read attempt, before we write commands again
            Serial.clear_read_buffer()

            Serial.autowrite()
            #IO_print("Serial Write Time", time.perf_counter() - time_start)
            Serial.autoread_t_last = time.time() # Reset after reading the serial devices untill


        # Get all the stuff sent by other processes and do what they ask
        #if IOToMainMultiprocessPipe.pipe_open:
        execution_list = IOToMainMultiprocessPipe.dump_pipe()
        if len(execution_list):
            #IO_print("To execute: ", execution_list)
            # Execute the functions sent by the other Processes
            IOToMainMultiprocessPipe.execute_funcs(execution_list)
            got_main_init = True

        # Check the LabJack is still plugged in, updates the connected status in main. Eogene
        if got_main_init:
            LJ.check_connection()
            if not test:
                Serial.try_reopen()

        # AutoRead from the labjack
        if got_main_init and LJ.LJ_open and LJ.autoread and (time.time() - LJ.autoread_t_last) > 1/LJ.autoread_freq:
            LJ.read()
            LJ.autoread_t_last = time.time()

        # Check both the frequency and if not testing and that autoread is enabled to read the serial ports and we have given time for the serial device to respond
        if got_main_init and not test and Serial.autoread and (time.time() - Serial.autoread_t_last) > read_delay_from_write:
            Serial.read_all_written_serial()
            read_serial_writes = True # Flag to say new writes can be sent since we read the old ones
            
        if len(IOToMainMultiprocessPipe.pipe_data):
            #IO_print(IOToMainMultiprocessPipe.pipe_data)
            MainPipe.send(IOToMainMultiprocessPipe.pipe_data)
            IOToMainMultiprocessPipe.pipe_data = []
        
        #time.sleep(1/update_rate - (time.time() % (1/update_rate)))
        
    # Save the last saved settings into the current space
    #IOSettings.save_settings()
    
