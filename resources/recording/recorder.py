#---------------------------------------------------------------------------------------------------
#   input_output.py contains all functions to do with communication in and out of the GUI
#   This includes the LabJack and all Serial communication
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------


from multiprocessing.connection import PipeConnection
from multiprocessing import Queue

import logging

from typing import Callable, Any, Hashable
Lookup_Dict = dict[int, tuple[Callable, tuple]]

from labjack import ljm

from datetime import datetime
import time
import random

# Local Imports

import constants

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping
from resources.recording.writer import Writer


def recording_process_loop(pipe: PipeConnection, logging_queue: Queue, test : bool = False) -> None: # 
    """
    The mainloop for the Recording Process
    """
     #---------------------------------------------------------------------------------------------------
    #   Global Functions
    #---------------------------------------------------------------------------------------------------

    def rec_print(*args : Any) -> None:
        print(constants.Settings.Recording.PROCESS_NAME, datetime.now(), '\t', *args)
    
    #---------------------------------------------------------------------------------------------------
    #   Lookup Dictionary for Sent int to Function Call
    #---------------------------------------------------------------------------------------------------

    LOOKUP_DICT : Lookup_Dict = {} # Format: int : [function, args] constants.Commands.Recording.RECORD : 

    #---------------------------------------------------------------------------------------------------
    #   Global Class Instances
    #---------------------------------------------------------------------------------------------------

    RecLog = ChildLogging(logging_queue, LOOKUP_DICT, rec_print)
    RecWriter = Writer(LOOKUP_DICT, RecLog, rec_print)

    RecMultiprocessPipe = MultiprocessPiping('Recording Child Pipe', pipe, LOOKUP_DICT, RecLog, rec_print)
        
    #-------------- -------------------------------------------------------------------------------------
    #   Testing
    #---------------------------------------------------------------------------------------------------
    
    t_delay = 1
    t_start = time.time()
    update_rate = 60
    
    #---------------------------------------------------------------------------------------------------
    #   Main Loop
    #---------------------------------------------------------------------------------------------------

    RecLog.log(logging.INFO, "Recording Process Started!")

    while RecMultiprocessPipe.pipe_open:

        RecMultiprocessPipe.pipe_data = []

        if RecMultiprocessPipe.pipe_open:
            execution_list = RecMultiprocessPipe.dump_pipe()
            if len(execution_list):
                #rec_print("To execute: ", execution_list)
                # Execute the functions sent by the other Processes
                RecMultiprocessPipe.execute_funcs(execution_list)
        
        if len(RecMultiprocessPipe.pipe_data):
            #rec_print(IOMultiprocessPipe.pipe_data)
            pipe.send(RecMultiprocessPipe.pipe_data)

        time.sleep(1/update_rate - (time.time() % (1/update_rate)))
        