#---------------------------------------------------------------------------------------------------
# Logging Manager
# A manager for logging, specifically starting and stopping the logging process itself
# For child process logging see utilities.log.py, and for the loop that this process runs, see logger.py
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

from multiprocessing import Process, Queue
from multiprocessing.connection import PipeConnection

# Local Imports

from utilities.multiprocessing import MultiprocessPiping
import logger

from typing import Callable

import constants


class LoggingManager():

    """
    Logging Manager Class

    A manager for logging, specifically starting and stopping the logging process itself
    For child process logging see utilities.log.py, and for the loop that this process runs, see logger.py

    Parameters
    ----------
    printer : Callable
            The print function to use to print the errors and information
    """

    def __init__(self, printer : Callable) -> None:
        self.printer = printer

        self.start_logger(restart=False)

        self.logging_enabled = True

    def define_process_pipes(self, Process_Pipes : list[MultiprocessPiping]):
        """
        Once all the process in the program have been initialized they need to be passed into the logger
        This is so that it knows which loggers to stop when logging is disabled and enabled
        """
        self.Process_Pipes = Process_Pipes
        
    #---------------------------------------------------------------------------------------------------
    #   Logging Functions
    #---------------------------------------------------------------------------------------------------

    def start_logger(self, name : str = 'Logger Process', restart: bool = True):
        """
        Starts the logger process
        returns the process, the queue to send the logs to and the logger for the main program
        """

        # Needs to check if the logging queue was already initialized
        # Because closing the queue will cause all logs to be lost, so it is not 
        # closed when the logger is closed
        if restart:
            self.logging_queue
        else:
            self.logging_queue = Queue(-1)

        self.logging_process = Process(target=logger.logger_process_loop, args=(self.logging_queue,), name=name)
        self.logging_process.start()

        self.printer("Queue and Process for:", name, "Opened Sucessfully")

    def close_logger(self, timeout : int | float = 1, restart: bool = True) -> None:
        """
        Closes the logger process
        Tries to close the process normally, but forces it if it fails
        """
        # Put the command on the queue to stop the logger process
        self.logging_queue.put_nowait(constants.Commands.Logger.LOGGER_CLOSE)

        self.logging_process.join(timeout=timeout)

        if isinstance(self.logging_process.exitcode, type(None)):
            # If we didnt recieve something back then we know that the process is probably broken so force close it
            self.printer("Queue and Process for:", self.logging_process.name, "Failed to Close Normally \nTrying to kill the process, NOTE: this may corrupt communications between proceeses")
            self.logging_process.terminate()

        if isinstance(self.logging_process.exitcode, type(None)):
            self.printer("Queue and Process for:", self.logging_process.name, "Failed to close at all, manual termination required")
        else:
            self.printer("Queue and Process for:", self.logging_process.name, "Closed Sucessfully")
            self.logging_process.join()

        if not restart:
            # If we are terminating the program for good we can close the queue, otherwise
            # We want to keep it open so when the logging restarts it does not lose data
            self.logging_queue.close()

    def disable_logging(self) -> None:
        """
        Disables Logging for all processes
        """

        self.logging_enabled = False

        self.close_logger()

        self.subprocess_change_logging(False)
        

    def enable_logging(self) -> None:
        """
        Enables Logging for all processes
        """
        self.logging_enabled = True

        self.start_logger()

        self.subprocess_change_logging(True)

    def subprocess_change_logging(self, enable : bool) -> None:
        """
        Changes the logging setting for a subprocess by appending either the 
        disable or enable command for logging to the list of data for it to execute
        after being sent through the pipe
        """
        for Process_Pipe in self.Process_Pipes:
            if enable:
                Process_Pipe.setup_pipe_send(constants.Commands.Logger.LOGGER_ENABLE)
            else:
                Process_Pipe.setup_pipe_send(constants.Commands.Logger.LOGGER_DISABLE)