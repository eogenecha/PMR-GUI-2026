#---------------------------------------------------------------------------------------------------
# GUI communicator
# Basic class which shows what functions all GUI communicators need to have to be able to be used by the GUI
# A GUI Communicator is a program which needs to talk to the GUI, but is in a different process and is not
# already a GUIElement

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# GUI Related
from utilities.GUI_handler import GUIHandler

# Multiprocessing related
from utilities.multiprocessing import MultiprocessPiping
from utilities.log import ChildLogging
import constants

from collections import deque
from typing import Any, Callable


class GUICommunicator:
    """
    GUI Communicator Class Initialization
    Class that is a base class for typing and function definitions universal to all GUI Communicators to be compatible with the GUI.
    This class shows what attributes each GUI communicator class needs to have

    A GUI Communicator is a program which needs to talk to the GUI, but is in a different process and is not
    already a GUIElement
    
    Parameters
    ----------  
    name : str
        The name of the component, must be unique
    MultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the IO Process
    HandlerMultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class with the Calculations Process
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    """
    
    def __init__(self, 
                 name : str, 
                 MultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                 HandlerMultiprocessingPipe : MultiprocessPiping, 
                 logger : ChildLogging,
                 printer : Callable,
                 test : bool = False,
                 ) -> None:
        
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = name

        # Needs a test mode, so it can be run without the system connected
        self.test = test

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe = MultiprocessingPipe

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        # Needs these attributes to use GUIHandler tells which attributes are to be sent and which to be recieved
        self.send_attr : list[str] = []
        self.recieve_attr : list[str] = []

        self.HandlerMultiprocessingPipe = HandlerMultiprocessingPipe

        self.GUI_Handler = GUIHandler(self)

    def _define_settings(self):
        """
        This is where the settings for the GUI Communicator is defined so it can be modified without
        changing the init when making child classes of GUI Communicator
        """
        self.settings = constants.Settings.IO.GUICommunicator

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : constants.Types.ReadoutsDict = {
            'register' : ('Setting Name', 'Setting Popup Description', 'Unit Description', '[Setting Unit]', 'Input Int', ()),
        }
    