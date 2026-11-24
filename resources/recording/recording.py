#---------------------------------------------------------------------------------------------------
#   recording.py contains all utility functions to do with recording data from the GUI for later
#   analysis in other software
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
import dearpygui.dearpygui as dpg

#---------------------------------------------------------------------------------------------------
#   Local Imports
#---------------------------------------------------------------------------------------------------

from resources.GUI import GUI_constants

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping

from multiprocessing.connection import PipeConnection
from resources.main.process_manager import ProcessManager
from resources.recording.recorder import recording_process_loop

from resources.GUI.GUI_element import GUIElement, PlotDataDict, ReadoutsDict, LimitDataDict
from resources.GUI.GUI_framework import GUIFramework

import time

import constants

from typing import Callable, Any


class Recorder(GUIElement):
    """
    Recorder Class Initialization
    Recorder contains all utility functions to do with recording data from the GUI for later analysis in other software

    Parameters
    ----------
    GUI_Objects : dict[str, GUIElement]
        A dicttionary containing all the GUI Elements that are desired to be recorded, with the key being the name of that GUI Element
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    recording_rate : float | int
        The rate at which to record the data from the GUI Elements
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    process_args : tuple[Any]
        The arguments to pass into the recording process
    enabled : bool
        Whether to enable or disable the recording
    test : bool
        The boolean that specifies if this class is in test mode or not. This disables the Pipe communication with the IO Process and random values are returned instead for this classes readouts.
    pos : tuple[int, int]
        The position on the GUI in pixels to render this classes GUI elements, like readouts and plots
    """

    def __init__(self,
                GUI_objects : dict[str, GUIElement],
                time_start : float, 
                recording_rate : float | int,
                logger : ChildLogging,
                printer : Callable,
                process_args : tuple[Any],
                enabled : bool = False,
                test : bool = False,
                pos : tuple[int, int] = (0, 0)
                ):
        
    
        # Needs to have setting to inheret defaults from, on factory reset of settings
        self._define_settings()
        
        # Needs a name
        self.name = 'Recorder' # Can hard-code since only 1 instance

        self.bypass = False # Recorder does not need to bypass

        self.time_start = time_start

        # Needs a status to tell if its working properly
        self._status = True # No Set function so allways assume working
        self.track_status = False # Dont need to track status with the frame count

        # Needs a test mode, so it can be run without the system connected
        self.test = test

        # Needs to know what position on the controller window it needs to build at
        self.pos = pos

        self._define_readouts()

        # Needs to know which values are needed to be displayed and recorded from the GUI this is inhereted from self.readouts
        self.GUI_attribute_names = self.readouts.keys()
        
        # Limits optional
        
        self.limits : LimitDataDict = {}
        
        for attr in self.GUI_attribute_names:
            self.limits.update({attr : (False, None)})

        # Needs some place to store the plot data
        self._define_plot_data()

        self.main_readouts = list(dict.fromkeys([series[0] for series_dicts in self.plot_data.values() for series in series_dicts.values()])) # List of readouts desired to be considered main (Removes duplicates)
        #print(self.main_readouts)
        self.non_main_readouts = [attribute for attribute in self.GUI_attribute_names if attribute not in self.main_readouts] # All attributes not main attributes

        # Status tags
        self.tag_sys_status_button = self.name + "_System_Status_Button"

        # Needs a GUI framework for actually making this elements GUI
        self.GUI_Framework = GUIFramework(self, time_start, 6000)

        # Needs a multiprocess pipe for knowing how to send commands to the input_output.py process for doing the IO
        self.MultiprocessingPipe : MultiprocessPiping

        # Needs to know which process its running on and to show logs and prints from that process (Otherwise really hard to tell where the print/log is from!)
        self.printer = printer
        self.logger = logger

        self.recording_rate = recording_rate
        
        self.GUI_objects = GUI_objects

        self.process_args = process_args

        self._enabled = enabled

        self.find_GUI_attr()


    def _define_settings(self):
        """
        This is where the settings for the GUI Element is defined so it can be modified without
        changing the init when making child classes of GUI Element
        """
        self.settings = constants.Settings.Main.Recorder

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : ReadoutsDict = {
            'recording_rate' : ('Recording Rate', 'Recording Rate (How often samples are taken for recording into the txt file)', 'Frequency', '[Hz]', 'Input Float', ('%.1f', )),
            'enabled' : ('Recording Enable', 'Enables or Disables the Recording', 'State', '[On/Off]', 'Button', ('On/Off',)),
        }


    def _define_readouts(self):
        """
        Recorder has no readouts
        """
        # Readouts and what to describe them as in the display GUI
        self.readouts : ReadoutsDict = {
            #'recording_rate' : ('Recording Rate', 'Recording Rate (How often samples are taken for recording into the txt file)', '[Hz]', 'Input Float', ('%.1f', )),
            #'enabled' : ('Recording Enable', 'Enables or Disables the Recording', '[On/Off]', 'Button', ('On/Off',)),
        }

        
    def _define_plot_data(self):
        """
        Recorder has no plots
        """

        # Needs some place to store the plot data
        self.plot_data : PlotDataDict = {}

    def find_GUI_attr(self):
        """
        Finds the recordable GUI attributes of all the passed in objects
        generates a tuple[tuple[object, tuple[str, ...]], ...]
        """
        objects_and_attr_to_record : list[tuple[str, ReadoutsDict]] = []

        for GUI_obj_name, GUI_obj in self.GUI_objects.items():
            object_and_attrs = GUI_obj.GUI_attributes()

            objects_and_attr_to_record.append(object_and_attrs)
        
        self.objects_and_attr_to_record : tuple[tuple[str, ReadoutsDict], ...] = tuple((objects_and_attr_to_record))

    def send_data_to_record(self):
        """
        Send the data inside objects_and_attr_to_record, IE the data that needs to be recorded
        through the pipe MultiprocessingPipe, to the recording process
        """

        # Only send if process running
        if self.enabled:
            pipe_data : list[tuple[str, Any]] = [('time [s]', time.time() - self.time_start)]

            # Go through all the objects and find the attributes to record
            for name, readouts in self.objects_and_attr_to_record:
                for attr in readouts.keys():
                    #print(object_inst.name, type(object_inst.name))
                    pipe_data.append((name + ' ' + attr + ' ' + readouts[attr][2], getattr(self.GUI_objects[name], attr)))

            # Send all the recorded attributes and object names to the recording process
            self.MultiprocessingPipe.setup_pipe_send(constants.Commands.Recording.RECORD, tuple((pipe_data)))
    
    def write(self):
        """
        Write is not applicable to the Recorder class so re-writing the function to not throw the warning everytime its called by the button to 
        turn on and off the recording
        """
        pass

    @property
    def enabled(self):
        """
        This is a property which adds a callback to the enabled change to stop / start the recording process
        automatically when enabled would be changed
        The actual storage of enabled is in self._enabled
        """
        return self._enabled

    @enabled.setter
    def enabled(self, value : bool):
        """
        Replaces the setattr for the enabled property
        """
        
        # We only have to do anything if its different
        if self._enabled == (not value):

            # Update the status to reflect the enabled state
            #self.status = value # Recording is not present on the status window so it does not need its status
            
            # If the process was never initialized before
            if not hasattr(self, 'RecordingProcessManager'):
                self.printer("I Made the recording Process")
                self.RecordingProcessManager = ProcessManager('Recorder', recording_process_loop, self.printer, self.logger, (self.process_args))
                self.MultiprocessingPipe = MultiprocessPiping('Record Parent Pipe', self.RecordingProcessManager.pipe_parent, {}, self.logger, self.printer)
                self.printer("self.MultiprocessingPipe: ", self.MultiprocessingPipe)

            # If the Recording Process is not running, then start one
            elif value and not self.RecordingProcessManager.process.is_alive(): 
                self.RecordingProcessManager = ProcessManager('Recorder', recording_process_loop, self.printer, self.logger, (self.process_args))
                self.MultiprocessingPipe = MultiprocessPiping('Record Parent Pipe', self.RecordingProcessManager.pipe_parent, {}, self.logger, self.printer)

            # If the Recording Process was just enabled and the old thread is still running, then warn the user about starting and stopping threads too quickly
            elif value and self.RecordingProcessManager.process.is_alive():
                self.printer('Recording Process is still shutting down, do not disable and enable it so fast')
                self.logger.log(self.logger.WARNING, 'Recording Process is still shutting down, do not disable and enable it so fast')
                raise Exception('Recording Process still running, when another was started')

            # If the Recording Process is disabled
            elif not value:
                self.RecordingProcessManager.close_process()
            
            # Update the new value
            self._enabled = value

    @enabled.getter
    def enabled(self):
        """
        Replaces the gatattr for the enabled property
        """
        return self._enabled

    def check_status(self):
        """
        Check Status does not do anything for Recorder as it does not connect to anything and therefore cannot be checked if it is connected
        """
        pass