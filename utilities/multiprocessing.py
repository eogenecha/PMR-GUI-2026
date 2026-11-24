#---------------------------------------------------------------------------------------------------
#   multiprocessing.py contains all utility functions to do with multiprocessing and communication 
#   between any child process and the main process
#   This includes functions for reading and writing to the pipe
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from multiprocessing.connection import PipeConnection

from typing import Callable, Hashable

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------
import logging
from utilities.log import ChildLogging

import constants


class MultiprocessPiping():
    """
    Multiprocesssing Piping handles all utility functions to do with pipes in multiprocessing, such as reading and writing to the pipe,
    closing the pipe and executing functions from commands in the pipe

    Parameters
    ----------
    pipe : PipeConnection
        The pipe object for communication betweeen different processes
    LOOKUP_DICT : Lookup_Dict
        The lookup dictionary that this class adds its function to in order to allow things to use its functionality
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
            The print function to use to print the errors and information

    """
    #---------------------------------------------------------------------------------------------------
    #   Pipe Functions
    #---------------------------------------------------------------------------------------------------

    def __init__(self, name : str, pipe : PipeConnection, LOOKUP_DICT : constants.Types.LookupDict, logger : ChildLogging, printer : Callable):
        self.name : str = name
        self.pipe : PipeConnection = pipe
        self.pipe_data : list  = []
        self.pipe_open : bool = True
        self.logger : ChildLogging =  logger
        self.printer : Callable = printer

        # Add the functions to LOOKUP_DICT that this class uses
        self.lookup_assignment(LOOKUP_DICT)

        self.LOOKUP_DICT : constants.Types.LookupDict = LOOKUP_DICT

    def lookup_assignment(self, LOOKUP_DICT : constants.Types.LookupDict):
        """
        Assigns the functions in this module into a LOOKUP DICT, which tells the main program this is called from what functions
        this class has which it can execute, given a key from a pipe
        """
        
        function_lookup = {
            constants.Commands.Special.PROCESS_CLOSE : (self.close_process, ())
        }

        LOOKUP_DICT.update(function_lookup)

    def close_process(self):
        """
        Closes the current process, by prventing the while loop from continuing so the process is idle
        Then send a command to main to terminate the process
        """
        # Prevents the loop from continuing, so the process is idle
        self.pipe_open = False

        # Sends the command to main to terminate this process
        self.setup_pipe_send(constants.Commands.Special.INDIVIDUAL_PROCESS_CLOSE, constants.Settings.IO.PROCESS_NAME)

    def dump_pipe(self) -> list:
        """
        Dumps all the commands on the pipe into a set for later execution
        """
        
        data_to_execute = []
        valid_command_indicies : list[int] = []

        while self.pipe.poll():
            recieved_data = self.pipe.recv()
            
            #IO_print('IO Recieved a Command: ', recieved_data)
            # Taking into account some functoins can be called without arguments,
            # so they just call an int which is not iterable
            if isinstance(recieved_data, int):
                data_to_execute.append(recieved_data)
            else:
                data_to_execute = data_to_execute + recieved_data

        # Remove duplicates using dictionary fromkeys()
        #data_to_execute = list(dict.fromkeys(data_to_execute))

        # Removing Duplicates if in a duplicate removal list
        for i in range(len(data_to_execute)):
            command = data_to_execute[i]
            #self.printer("Iteration: ", i)
            #self.printer("Command to Check", command)
            
            # Check if the command is in the duplicate removal list
            if not isinstance(command, int) and command[0] in constants.Commands.LJ_DUPLICATES:
                #self.printer("Command was LJ DUPLCATE")
                # If nothing in valid_commands, then automatically valid
                if not len(valid_command_indicies):
                    #self.printer("Command was added since nothing else in valid_commands", [data_to_execute[j] for j in valid_command_indicies])
                    valid_command_indicies.append(i)
                else:
                    # Go through the current valid commands
                    found_match = False

                    for index in valid_command_indicies:
                        # Check if the registers were the same, since then if we were to read or write to them again it makes no sense
                        
                        if (not isinstance(data_to_execute[index], int)) and (data_to_execute[index][0] in constants.Commands.LJ_DUPLICATES) and command[1][1] == data_to_execute[index][1][1]:
                            found_match = True
                            #self.printer("Command was Invalid since it matched", data_to_execute[index])
                            #self.printer("Current valid Indicies", valid_command_indicies, "Index to remove", index, "Current Index", i)
                            valid_command_indicies.remove(index) # Remove the old index the new value matched with, so we keep the most recent
                            valid_command_indicies.append(i) # Add the new index to the valid list
                            
                            break
                    # If we didnt find a match its also valid
                    if not found_match:
                        #self.printer("Command was valid since no match was found", [data_to_execute[j] for j in valid_command_indicies])
                        valid_command_indicies.append(i)
            else:
                #self.printer("Command was NOT LJ DUPLCATE so add it as long as its not a full duplicate of another")
                if not len(valid_command_indicies):
                    valid_command_indicies.append(i)
                # If the command is in the command list already, then remove the matching index
                else: 
                    found_match = False

                    for index in valid_command_indicies:
                        if command == data_to_execute[index]: 
                            found_match = True
                            #self.printer("Command was Invalid since it matched", data_to_execute[index])
                            #self.printer("Current valid Indicies", valid_command_indicies, "Index to remove", index, "Current Index", i)
                            valid_command_indicies.remove(index) # Remove the old index the new value matched with, so we keep the most recent
                            valid_command_indicies.append(i) # Add the new index to the valid list
                            break

                    # If we didnt find a match its also valid
                    if not found_match:
                        #self.printer("Command was added since its not a full duplicate", [data_to_execute[j] for j in valid_command_indicies])
                        valid_command_indicies.append(i)
                    
        #self.printer("Old:", data_to_execute, "New:", [data_to_execute[j] for j in valid_command_indicies])
        
        return [data_to_execute[j] for j in valid_command_indicies]

    def execute_funcs(self, data_to_execute : list, Lookup_Dictionary : constants.Types.SerialLookupDict | constants.Types.LookupDict | None = None) -> None: 
        """
        Executes all functions contained in the set data_to_execute
        Optional to change the lookup dictionary for this function. Used for efficient lookup of LabJack Registers to set functions.
        """

        if isinstance(Lookup_Dictionary, type(None)):
            LOOKUP_DICT = self.LOOKUP_DICT
        else:
            LOOKUP_DICT = Lookup_Dictionary

        for command in data_to_execute:
            #self.printer(command)
            if isinstance(command, (tuple)): # Checks if arguments for the function were sent along
                # Gets the command and the args for it
                command_to_perform = command[0]
                args = command[1]

                # If 
                #if len(args) == 1:
                #    args = args[0]
                
                # If args sent then use those arguments instead of the defaults
                func, _ = LOOKUP_DICT.get(command_to_perform, (None, None))
                if isinstance(func, type(None)):
                   func = self.default_func
                   args = (command_to_perform, args)
            
            else:
                func, args = LOOKUP_DICT.get(command, (self.default_func, command))

            if isinstance(args, (tuple)):
                if not len(args):
                    func()
                else:
                    func(*args)
            else:
                func(args)

    def default_func(self, *args : tuple) -> None:
        """
        If the command sent through the pipe was not valid, this function is called
        """

        if len(args) > 1:
            command = args[0]
            arguments = args[1]
        elif len(args) > 0:
            command = args[0]
            arguments = tuple()
        else:
            command = args
            arguments = tuple()

        self.printer("Invalid command of: ", command, 'with arguments: ', arguments, 'Recieved through: ', self.name)
        self.logger.log(logging.WARNING, "Invalid command of: ", command, 'with arguments: ', arguments, 'Recieved through: ', self.name)

    def setup_pipe_send(self, command : int, *args : Hashable) -> None:
        """
        Sets up the data to be sent to along a pipe, formats the command and passed arguments into the correct format
        The arguments for the function must be hashable, IE they are unmodifiable and not passed by reference like a list
        """
        # If arguments then send as a tuple, otherwise can just send the command itself
        if len(args):
            self.pipe_data.append(tuple((command, args)))
        else:
            self.pipe_data.append(command)

    def priority_pipe_send(self, command : int, *args : Hashable) -> None:
        """
        Like setup_pipe_send, but places the command at the start of the pipe_data list so that it gets executed first at the reciever

        Sets up the data to be sent to along a pipe, formats the command and passed arguments into the correct format
        The arguments for the function must be hashable, IE they are unmodifiable and not passed by reference like a list
        """
        if len(args):
            self.pipe_data.insert(0, tuple((command, args)))
        else:
            self.pipe_data.insert(0, command)