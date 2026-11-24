#---------------------------------------------------------------------------------------------------
#   GUI_handler.py contains a class that handles the GUI updates for main
#   It allows for GUI elements to be in other processes and then be transferred and updated in the
#   main GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
from __future__ import annotations

from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from resources.GUI.GUI_element import GUIElementHandler
    from resources.GUI.GUI_communicator import GUICommunicator

from utilities.log import ChildLogging

from utilities.multiprocessing import MultiprocessPiping

import constants

from typing import Callable, Any

class GUIHandler:
    """
    GUI Handler Class Initialization

    Handles the GUI updates for main from classes that run in other processes
    It allows for GUI elements to be in other processes and then be transferred and updated in the
    main GUI

    Parameters
    ----------
    GUI_Element : GUIElementHandler | GUICommunicator
        Must be a GUIElementHandler or GUICommunicator, this is the GUI Element readouts that will be used for the GUI updates betweeen processes
    """

    def __init__(self, GUI_Element : GUIElementHandler | GUICommunicator) -> None:
        
        self.MultiprocessingPipe = GUI_Element.HandlerMultiprocessingPipe
        self.GUI_Element = GUI_Element

        # Assign the lookup dict for the handler to the GUI_Element
        # setattr(self.GUI_Element, 'handler_assign_lookup_dict', self.assign_lookup_dict)

    
    def assign_lookup_dict(self, HANDLER_LOOKUP_DICT : constants.Types.HandlerLookupDict) -> None:
        """
        This creates the lookup dictionary contains all the lookups for the different update functions, which are
        needed to return updates from the GUI
        """

        HANDLER_LOOKUP_DICT.update({
            self.GUI_Element.name : (self.recieve_object_updates, ())
        })
    
    def send_object_updates(self):
        """
        Sends the updated object parameters to another process to update an object there
        """

        pipe_data = []
        
        for attr in self.GUI_Element.send_attr:
            pipe_data.append(tuple((attr, getattr(self.GUI_Element, attr))))

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.Calculation.HANDLER_LOOKUP, tuple((self.GUI_Element.name, (tuple((pipe_data)), ))))

        #print(self.MultiprocessingPipe.pipe_data)

    def recieve_object_updates(self, attr_to_update : tuple[tuple[str, Any], ...]):
        """
        Recieves the updated object parameters from another process to update the GUI Element here
        """

        #print(attr_to_update)

        for attr, value in attr_to_update:
            setattr(self.GUI_Element, attr, value)

        #self.GUI_Element.update_GUI() # Updates the GUI to match the new value sent


    