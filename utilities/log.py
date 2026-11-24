#---------------------------------------------------------------------------------------------------
#   DESCRIPTION:
#
#   This is a file that is used as a utility to initialize the logging child process in every process
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
# Module imports
from logging import Logger
import logging.handlers

from typing import Any, Callable
Lookup_Dict = dict[int, tuple[Callable, tuple]]

# Local imports
import constants
from multiprocessing import Queue

class ChildLogging():
    """
    Logging is a class which is used as a utility to initialize the logging child queue in every process
    
    Parameters
    ----------
    logging_queue : Queue
        The queue object that contains the logs from all GUI Elements that are capable of logging
    LOOKUP_DICT : Lookup_Dict
        The lookup dictionary that this class adds its function to in order to allow things to use its functionality
    printer : Callable
            The print function to use to print the errors and information
    """

    def __init__(self, logging_queue : Queue, LOOKUP_DICT : Lookup_Dict, printer : Callable):
        self.logging_queue : Queue = logging_queue
        self.logging_enabled : bool = constants.Settings.LOGGING
        self.log_level : int = self.set_log_level()
        self.logger : Logger = self.child_logging_configurer(self.logging_queue)
        self.printer : Callable = printer
    
        self.lookup_assignment(LOOKUP_DICT)

        # So each class using this does not need to also import logging, stored here as well
        self.WARNING : int = logging.WARNING
        self.CRITICAL : int = logging.CRITICAL
        self.WARN : int = logging.WARN
        self.INFO : int = logging.INFO
        self.DEBUG : int = logging.DEBUG
        self.FATAL : int = logging.FATAL
        self.ERROR : int = logging.ERROR

    def lookup_assignment(self, LOOKUP_DICT : Lookup_Dict):
        """
        Assigns the functions in this module into a LOOKUP DICT, which tells the main program this is called from what functions
        this class has which it can execute, given a key from a pipe
        """
        
        function_lookup = {
            constants.Commands.Logger.LOGGER_ENABLE: (self.enable_logging, ()),
            constants.Commands.Logger.LOGGER_DISABLE: (self.disable_logging, ())
        }

        LOOKUP_DICT.update(function_lookup)
    #---------------------------------------------------------------------------------------------------
    #   Debug / Logging Functions
    #---------------------------------------------------------------------------------------------------
    
    def set_log_level(self):
        if constants.Settings.DEBUG:
            return logging.DEBUG
        else:
            return logging.INFO

    def child_logging_configurer(self, queue : Queue) -> Logger:
        """
        Configures the logger for this Process, so it can log to the same local file
        """

        handler = logging.handlers.QueueHandler(queue)  # Create a logging handler that passes the logs to the queue
        child_logger = logging.getLogger()  # Create a logger for this process
        child_logger.addHandler(handler) # Add the local logger to the handler for the queue
        
        child_logger.setLevel(self.log_level) # send all messages, for demo; no other level or filter logic applied.

        return child_logger

    def log(self, level : int, *args : Any) -> None:
        """
        Logs the provided message with severity of level (See logging.WARNING, logging.INFO etc..) 
        Works the same as the print function, any arguments passed are turned into a single string.
        """
        
        if self.logging_enabled:
            str_args = ''  # created en empty string 
            for element in args:
                str_args += str(element) + " "
            self.logger.log(level, str_args)

        #else:
            #self.printer('logging disabled')

    def disable_logging(self) -> None:
        """
        Disables Logging
        """
        self.logging_enabled = False

    def enable_logging(self) -> None:
        """
        Enables Logging
        """
        self.logging_enabled = True