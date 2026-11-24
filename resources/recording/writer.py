#---------------------------------------------------------------------------------------------------
#   writer.py contains the function to actually write the data from recording.py to a file
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from multiprocessing.connection import PipeConnection

import time
from datetime import datetime

import constants

from typing import Callable, Any
Lookup_Dict = dict[int, tuple[Callable, tuple]]


class Writer():
    """
    Writer Class Initialization
    
    Writer is the class that deals with converting the pickled object through the pipe from the Recording
    class in the GUI and then writing it into a readable file for easy analysis in excel or python

    Parameters
    ----------
    LOOKUP_DICT : Lookup_Dict
        The lookup dictionary that this class adds its function to in order to allow things to use its functionality
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    file_loc : str
        The location to which to write the recorded data into

    """
    
    def __init__(self,
                LOOKUP_DICT : Lookup_Dict,
                logger : ChildLogging,
                printer : Callable,
                file_loc : str = constants.Settings.Recording.FILE_LOC):
        
        self.logger = logger
        self.printer = printer
        self.file_loc = file_loc
        
        self.file_name = file_loc + r'\recording_' + str(datetime.now()).split('.')[0].replace(':', '_') + '.txt'
        

        self.loop = True
        self.file_exists = False

        self.lookup_assignment(LOOKUP_DICT)

    def lookup_assignment(self, LOOKUP_DICT : Lookup_Dict) -> None:
        """
        This creates the lookup dictionary contains all the lookups for the different update functions, which are
        needed to return updates from the GUI
        """
        LOOKUP_DICT.update({
            constants.Commands.Recording.RECORD : (self.write_to_text, ())
        })

    def define_header(self, data_to_write : tuple[tuple[str,  Any], ...]):
        """
        Defines the header for the data that is going to be recorded
        """

        self.header = []

        for attr, value in data_to_write:
            self.header.append(attr)

        # Create file to start recording data into
        f = open(self.file_name, "w")
        f.write('\t'.join(str(x) for x in self.header) + '\n')
        f.close()

        self.printer('Recording to: ', self.file_name)

        self.file_exists = True

    def write_to_text(self, data_to_write : tuple[tuple[str,  Any], ...]):
        """ 
        Writes the current data to a file when called
        """

        if not self.file_exists:
            self.define_header(data_to_write)

        allignment_dict = dict(data_to_write)

        f = open(self.file_name, "a")

        #self.printer('Writing to File: ', '\t'.join(str(allignment_dict.get(attr)) for attr in self.header) + '\n')

        # Since things are sent dynamically the order can change, so allign it back to the header
        f.write('\t'.join(str(allignment_dict.get(attr)) for attr in self.header) + '\n') 
        f.close()

        
     