#---------------------------------------------------------------------------------------------------
#   GUI_handler.py contains a class that handles the GUI updates for main
#   It allows for GUI elements to be in other processes and then be transferred and updated in the
#   main GUI
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from utilities.log import ChildLogging

from utilities.multiprocessing import MultiprocessPiping

import constants

from typing import Callable, Any

Lookup_Dict = dict[int, tuple[Callable, tuple]]

class GUIHandler():
    """
    Handles the GUI updates for main from classes that run in other processes
    It allows for GUI elements to be in other processes and then be transferred and updated in the
    main GUI

    Takes as parameters all the instantiated objects which the data from them needs to be transferred
    to the main program running the GUI, and a list of all the attributes from that object that need to be sent

    Format of objets_to_send_to_GUI list[tuple[object, list]] -> list of tuple containing the object itself,
    and a list of the variables from that object to send
    """
    def __init__(self, objects_to_send : list[tuple[object, list]], MultiprocessingPipe : MultiprocessPiping, LOOKUP_DICT : Lookup_Dict) -> None:
        
        self.MultiprocessingPipe = MultiprocessingPipe
        self.objects_to_send = objects_to_send
        self.lookup_assignment(LOOKUP_DICT)

        self.objects_to_update = {object_list[0].name : object_list[0] for object_list in self.objects_to_send} # type: ignore 
    
    def lookup_assignment(self, LOOKUP_DICT : Lookup_Dict) -> None:
        """
        This creates the lookup dictionary contains all the lookups for the different update functions, which are
        needed to return updates from the GUI
        """
        LOOKUP_DICT.update({
            constants.Commands.Special.GUI_UPDATE : (self.recieve_object_updates, ())
        })
    
    def send_object_updates(self):
        """
        Sends the updated object parameters to another process to update an object there
        """

        pipe_data = []

        for object_inst, attributes in self.objects_to_send:
            updated_data = []
            for attr in attributes:
                updated_data.append(tuple((attr, getattr(object_inst, attr))))

            pipe_data.append(tuple((object_inst.name, tuple(updated_data)))) # type: ignore

        self.MultiprocessingPipe.setup_pipe_send(constants.Commands.Special.GUI_UPDATE, tuple((pipe_data)))

        #print(self.MultiprocessingPipe.pipe_data)

    def recieve_object_updates(self, objects_to_update : tuple[tuple[str, tuple[tuple[str, Any], ...]], ...]):
        """
        Recieves the updated object parameters to another process to update an object there
        """

        for object_inst_str, attr_and_value_to_set in objects_to_update:
            obj = self.objects_to_update.get(object_inst_str)
            
            for attr, value in attr_and_value_to_set:
                setattr(obj, attr, value)

            if hasattr(obj, 'update_GUI'): # Check if we are dealing with the GUI
                obj.update_GUI() # type: ignore -> Updates the GUI to match the new value sent


    