#---------------------------------------------------------------------------------------------------
# GUI helper
# Basic class which shows what functions all GUI helpers need to have to be able to be used by the GUI
# A GUI helper is a program which assists in the function of the GUI (Or can be in other processes even)
# but it needs to be able to interface with settings.py, to save values betweeen runs of the GUI

#---------------------------------------------------------------------------------------------------
# Imports
#---------------------------------------------------------------------------------------------------

# GUI Related

# Multiprocessing related
from utilities.log import ChildLogging
import constants

from typing import Any, Callable


class GUIHelper:
    """
    GUI Helper Class Initialization
    Class that is a base class for typing and function definitions universal to all GUI Helpers to be compatible with the GUI.
    This class shows what attributes each GUI Helper class needs to have

    A GUI helper is a program which assists in the function of the GUI (Or can be in other processes even)
    but it needs to be able to interface with settings.py, to save values betweeen runs of the GUI
    
    Parameters
    ----------  
    name : str
        The name of the component, must be unique
    logger : ChildLogging
        The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    """
    
    def __init__(self, 
                 name : str, 
                 logger : ChildLogging,
                 printer : Callable,
                 ) -> None:
        
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = name

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

    def _define_settings(self):
        """
        This is where the settings for the GUI Helper is defined so it can be modified without
        changing the init when making child classes of GUI Helper
        """
        self.settings = constants.Settings.IO.GUIHelper

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : constants.Types.ReadoutsDict = {
            'register' : ('Setting Name', 'Setting Popup Description', 'Unit Description', '[Setting Unit]', 'Input Int', ()),
        }
    