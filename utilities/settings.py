#---------------------------------------------------------------------------------------------------
#   settings.py contains all utility functions to do with saving and loading settings across different
#   runs of the file 
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from __future__ import annotations

from typing import Callable, TYPE_CHECKING

import json
import logging
from logging import Logger

import inspect
import traceback
from multiprocessing.connection import PipeConnection
from multiprocessing import Queue
from threading import Thread, Condition

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------

if TYPE_CHECKING:
    from resources.GUI.GUI_element import GUIElement
    from resources.GUI.GUI_communicator import GUICommunicator
    from resources.GUI.GUI_helper import GUIHelper

from utilities.multiprocessing import MultiprocessPiping

from utilities.log import ChildLogging
import constants 

from typing import Any

class Settings():

    """
    Settings Class initializes the Default Settings Class from the constants file to load in the
    default settings for the program

    It uses the attributes of that class and loads then into this one so they can be used and modified

    Parameters
    ----------
    GUI_Element_Dict : dict[str, GUIElement | GUICommunicator | GUIHelper]
        A dicttionary containing all the GUI Elements that are desired to be saved in a seetings save or load, with the key being the name of that GUI Element
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information

    """
    
    # Only the differences to the defaults in settings should be saved and set in this class
    def __init__(self, GUI_Element_Dict : dict[str, GUIElement | GUICommunicator | GUIHelper], logger : ChildLogging, printer : Callable) -> None:
        
        self.class_groups = GUI_Element_Dict
        self.printer : Callable = printer
        self.logger : ChildLogging = logger
        
    #---------------------------------------------------------------------------------------------------
    #   Settings Loading / Saving Functions
    #---------------------------------------------------------------------------------------------------

    def load_settings(self, json_file_loc : str | None = None, default = False) -> None:
        """
        Loads the IO settings from the settings.json file to maintain settings across runs
        """
        
        if not isinstance(json_file_loc, type(None)):
            file_loc : str = json_file_loc
        elif default:
            file_loc : str = self.JSON_LOC_DEFAULT # pyright: ignore[reportAttributeAccessIssue]
        else:
            file_loc : str = self.JSON_LOC # pyright: ignore[reportAttributeAccessIssue]

        # Load the json file and convert to a dict
        with open(file_loc, 'r') as json_file: 
            json_object : dict[str, dict[str, dict[str, Any]]] = json.load(json_file)
            #self.printer(json_object)
            
        for (obj_instance_name, saved_obj_attr_dict) in dict(json_object[constants.Settings.NAME]).items():
            # Go through each object and find what attributes it has saved
            #self.printer('Object and saved attributes: ', obj_instance_name, saved_obj_attr_dict)
                
            for attr, val in dict(saved_obj_attr_dict).items():
                # Go through each attribute and its value
                #self.printer('Setting atribute and value: ', attr, val)
                
                # Try to set the attribute to the object with the same name
                try:
                    setattr(self.class_groups[obj_instance_name], attr, val) 
                except Exception as e:
                    self.logger.log(logging.WARNING, "Exception: ", traceback.format_exc(), "\nClass: " + str(obj_instance_name) + " may not exist in the current scope but is saved in the json file, manually delete it from the json file or save the current settings")
                    self.printer("Exception: ", traceback.format_exc(), "\nClass: " + str(obj_instance_name) + " may not exist in the current scope but is saved in the json file, manually delete it from the json file or save the current settings")
                    break


    def filter_class_attribute_dict(self, class_inst : object, constant_class : object) -> dict:
        """
        Filters the class attributes in the reflection of the class in __dict__, to not include python builtins and functions
        As well as the multiprocessing and logging objects which change every time the program is run
        """
        '''
        for (key, value) in class_inst.__dict__.items():
            if (not key.startswith('__') and not key.endswith('__') and not callable(value)):
                self.printer('Thing, Type: ', value, type(value))
        
            if (not key.startswith('__') and not key.endswith('__') and not callable(value) 
            and not (isinstance(value, ChildLogging)) 
            and not (isinstance(value, MultiprocessPiping)) 
            and not (isinstance(value, PipeConnection))
            and not (isinstance(value, dict)) # lookup dict filtering
            and not (isinstance(value, Thread)) # Threading removal
            and not (isinstance(value, Condition)) # Threading removal
            )} # or inspect.isclass(value) 
        """
        '''
        
        filtered_constants_dict = {key : value for (key, value) in constant_class.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))}

        #print('Filtered Constants Dict', filtered_constants_dict)

        filtered_class_dict = {key : getattr(class_inst, key) for key in filtered_constants_dict.keys()}
        
        #print('Filtered Class Dict', filtered_class_dict)
        
        return filtered_class_dict

    def save_settings(self, json_file_loc : str | None = None) -> None:
        """
        Saves the current IO settings into the settings.json file to maintain settings across runs
        """        
        if not isinstance(json_file_loc, type(None)):
            file_loc : str = json_file_loc
        else:
            file_loc : str = self.JSON_LOC # pyright: ignore[reportAttributeAccessIssue]

        class_differences_dict = dict()

        for element_name, element in self.class_groups.items(): # Go through all classes pairs
            # Go through each GUI element and find what attributes are in the settings constants file
            #self.printer('GUI Element: ', element_name)
            class_differences_dict.update({element_name : self.filter_class_attribute_dict(element, element.settings)}) # since cant specify length of lists since they are mutable, so will throw type error here

        with open(file_loc, 'w') as json_file: # type: ignore -> JSON_LOC will be defined in the instantiation of the settings class based on inheritance
            # Dump the dict into the json file, in another object with the Settings name (The name of the settings for this .py file) as the main json object holding the individual class attributes
            json.dump({constants.Settings.NAME : class_differences_dict}, json_file, indent=4)


