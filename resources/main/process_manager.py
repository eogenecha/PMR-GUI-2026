#---------------------------------------------------------------------------------------------------
# Process Manager
# A manager for pipes and processes, so that it can all be tracked easily
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

from multiprocessing import Process, Pipe, Queue
from multiprocessing.connection import PipeConnection

# Local Imports

from utilities.log import ChildLogging
import logging

from typing import Callable, Any

import constants

class ProcessManager():
    """
    Process Manager Class

    Process Manager is a manager for pipes and processes, so that it can all be tracked, started, stopped etc..
    Process Manager opens a process when called, with a name, the target of the process, as well as any args to be
    passed to the process

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    target : Callable
        The target function for this process to run when open_process() is called
    printer : Callable
        The print function to use to print the errors and information
    logger : ChildLogging
        The logger to use to log the errors and information
    process_args : tuple
        The arguments to pass into the target function
    """

    def __init__(self, name : str, target : Callable, printer : Callable, logger : ChildLogging, process_args : tuple = ()) -> None:
        self.printer = printer
        self.logger = logger

        self.open_process(name, target, process_args)

        self.pipe_open = True
    
    #---------------------------------------------------------------------------------------------------
    #   Process Functions
    #---------------------------------------------------------------------------------------------------

    def open_process(self, name : str, target : Callable, args : Any):
        """
        Function to open the process, with nname and target function with arguments args
        """

        self.pipe_parent, self.pipe_child = Pipe()
        self.process = Process(target=target, args=(self.pipe_child, *args), name=name)

        self.printer("Pipe and Process for:", name, "Created Sucessfully")

        self.logger.log(logging.INFO, "Pipe and Process for:", name, "Created Sucessfully")
        
        self.process.start()

        if self.process.is_alive():
            self.logger.log(logging.INFO, "Pipe and Process for:", name, "Started Running")
        else:
            self.logger.log(logging.CRITICAL, "Pipe and Process for:", name, "Are not running, did not start correctly")

    def close_process(self, timeout : float | int = 1) -> None:
        """
        Function which closes a process, it first tries to join, but if that fails it forcefully terminates it
        """

        self.pipe_parent.send(constants.Commands.Special.PROCESS_CLOSE)

        self.process.join(timeout=timeout) # Join the process correctly

        self.pipe_parent.close() # Close the pipe so no communicatoin can be done, even if process didnt close properly

        #self.printer("IS process Still alive?: ", self.process.is_alive())

        if isinstance(self.process.exitcode, type(None)):
            # If we didnt recieve something back then we know that the process is probably broken so force close it
            self.printer("Pipe and Process for:", self.process.name, "Failed to Close Normally \nTrying to kill the process, NOTE: this may corrupt communications between proceeses")
            self.logger.log(logging.WARNING, "Pipe and Process for:", self.process.name, "Failed to Close Normally \nTrying to kill the process, NOTE: this may corrupt communications between proceeses")
            self.process.terminate()
            self.process.join(timeout=timeout) # Join the process correctly
        
        if isinstance(self.process.exitcode, type(None)):
            self.printer("Pipe and Process for:", self.process.name, "Failed to close at all, manual termination required")
            self.logger.log(logging.CRITICAL, "Pipe and Process for:", self.process.name, "Failed to close at all, manual termination required")

        else:
            self.printer("Pipe and Process for:", self.process.name, "Closed Sucessfully")
            self.logger.log(logging.INFO, "Pipe and Process for:", self.process.name, "Closed Sucessfully")


        # Stop looping / reading and sending information to those processes if they dont exist anymore
        self.pipe_open = False