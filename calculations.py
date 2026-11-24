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

import threading

import logging

from typing import Any, Hashable, Callable

from labjack import ljm

from datetime import datetime
import time
import random

# Local Imports

import constants
from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping
from utilities.settings import Settings as Setting
from utilities.GUI_handler import GUIHandler

from resources.GUI.GUI_communicator import GUICommunicator

from resources.calculations.PID import PIDController

class Settings(constants.Settings.Calculations, Setting):
    pass

if TYPE_CHECKING:
    from resources.GUI.GUI_element import GUIElement
    from resources.GUI.GUI_helper import GUIHelper
 
def cal_process_loop(MainPipe: PipeConnection, logging_queue: Queue, test : bool = False) -> None: #, IOPipe : PipeConnection

    #---------------------------------------------------------------------------------------------------
    #   Global Functions
    #---------------------------------------------------------------------------------------------------

    def cal_print(*args : Any) -> None:
        print(Settings.PROCESS_NAME, datetime.now(), '\t', *args)
    
    def handler_lookup_dict(command_to_execute : tuple[tuple[str, tuple[str, int | float]], ...]):
        """
        This function is called when the command sent back from the multiprocessing MainPipe was a handler command, 
        The function then looks for the matching name of the object to update in the handler lookup dict
        to send the updated values to the correct place

        """
        #print("Handler Command to Execute: ", command_to_execute)
        CalToMainMultiprocessPipe.execute_funcs([command_to_execute], handler_lookup)

    def reassign_function_cal_lookup(cal_lookup : constants.Types.LookupDict):
        """
        Reassigns the LOOKUP_DICT when processs or pipes, restart due to crashes to update the references to the new objects
        """
        
        CalLog.lookup_assignment(cal_lookup)
        CalToMainMultiprocessPipe.lookup_assignment(cal_lookup)

        handler_lookup : constants.Types.HandlerLookupDict = {}

        for element in Handler_Elements:
            element.GUI_Handler.assign_lookup_dict(handler_lookup)

        cal_lookup.update({
            constants.Commands.Calculation.HANDLER_LOOKUP : (handler_lookup_dict, ()),
            constants.Commands.Settings.SETTINGS_LOAD : (CalSettings.load_settings, ()),
            constants.Commands.Settings.SETTINGS_SAVE : (CalSettings.save_settings, ()),
            constants.Commands.Settings.SETTINGS_LOAD_DEFAULT : (CalSettings.load_settings, (None, True)),
            constants.Commands.Settings.SETTINGS_LOAD_CUSTOM : (CalSettings.load_settings, ()),
            constants.Commands.Settings.SETTINGS_SAVE_AS : (CalSettings.save_settings, ()),
        })

        return cal_lookup, handler_lookup
    #---------------------------------------------------------------------------------------------------
    #   Lookup Dictionary for Sent int to Function Call
    #---------------------------------------------------------------------------------------------------

    cal_lookup : constants.Types.LookupDict = dict() # Format: int : [function, args]

    #---------------------------------------------------------------------------------------------------
    #   Global Class Instances
    #---------------------------------------------------------------------------------------------------
    
    CalLog = ChildLogging(logging_queue, cal_lookup, cal_print)
    CalToMainMultiprocessPipe = MultiprocessPiping('Cal Child Pipe', MainPipe, cal_lookup, CalLog, cal_print)

    #CalToIOMultiprocessPipe = MultiprocessPiping('IO to Cal Pipe', IOPipe, cal_lookup, CalLog, cal_print) # Can add this back if ever need communication between IO and Calculation

    Throttle_PID = PIDController('Throttle', 0, 50, CalToMainMultiprocessPipe, CalLog, cal_print, 100, 0, 20, 20, limits=(0, 100))

    Handler_Elements : list[GUICommunicator] = [Throttle_PID]

    Cal_Elements : dict[str, GUIElement | GUICommunicator | GUIHelper] = {Throttle_PID.name : Throttle_PID}
    
    CalSettings = Settings(Cal_Elements, CalLog, cal_print)

    CalSettings.load_settings()

    cal_lookup, handler_lookup = reassign_function_cal_lookup(cal_lookup)

    Throttle_PID.default_critical_parameters() # Needed to reset what was stored in the settings
    
    #-------------- -------------------------------------------------------------------------------------
    #   Testing
    #---------------------------------------------------------------------------------------------------
    
    t_delay = 1
    t_start = time.time()
    update_rate = 60
    
    #---------------------------------------------------------------------------------------------------
    #   Main Loop
    #---------------------------------------------------------------------------------------------------

    CalLog.log(logging.INFO, "Calculations Process Started!")

    while CalToMainMultiprocessPipe.pipe_open:

        #if CalToMainMultiprocessPipe.pipe_open:
        execution_list = CalToMainMultiprocessPipe.dump_pipe()
        if len(execution_list):
            #cal_print("To execute: ", execution_list)
            # Execute the functions sent by the other Processes
            CalToMainMultiprocessPipe.execute_funcs(execution_list)
        
            # Send the updates to the other process for GUI updates on the calculations
            # Only need to do this if we got an update from main.py
            Throttle_PID.GUI_Handler.send_object_updates()

        #cal_print(Throttle_PID.__dict__)

        if len(CalToMainMultiprocessPipe.pipe_data):
            #cal_print("Cal data sent to main: ", CalToMainMultiprocessPipe.pipe_data)
            MainPipe.send(CalToMainMultiprocessPipe.pipe_data)
            CalToMainMultiprocessPipe.pipe_data = []

        #time.sleep(1/update_rate - (time.time() % (1/update_rate)))
        

    # Save the last saved settings into the current space

    #CalSettings.save_settings()
    
