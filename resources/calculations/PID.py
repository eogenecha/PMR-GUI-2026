#---------------------------------------------------------------------------------------------------
#   PID.py contains a class that can be initialized to create a PID controller for any system
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

from resources.GUI.GUI_communicator import GUICommunicator
from utilities.GUI_handler import GUIHandler

from utilities.log import ChildLogging
from utilities.multiprocessing import MultiprocessPiping
import threading
#from utilities.decorators import track_changes

import time

import constants

from typing import Callable, Any

#@track_changes
class PIDController(GUICommunicator):
    """
    PID_Controller contains all the functions needed to perform PID calculations to control a system

    Parameters
    ----------
    name : str
        The name of the PID Controller, must be unique
    input_reading : float | int
        The current reading of the device that needs to be controlled
    setpoint : float | int
        The target reading that you wish to achieve with the PID controller
    HandlerMultiprocessingPipe : MultiprocessPiping
        The Multiprocessing Pipe that handles all Pipe communication for this class
    logger : ChildLogging
            The logger to use to log the errors and information
    printer : Callable
        The print function to use to print the errors and information
    kp : float | int
        The proportional constant
    ki : float | int
        The integral constant
    kd : float | int
        The derrivative constant
    PID_Freq : float | int
        The frequency of the PID updates in seconds (1/time of PID updates)
    limits :  tuple[int | float | None, int | float | None]
        The limits of the control_output of the PID controller see PID_limiter, (min, max)
    enabled :  bool
        Whether the PID Controller is enabled or not

    """
    
    def __init__(self,
                name : str,
                input_reading : float | int,
                setpoint : float | int,
                HandlerMultiprocessingPipe : MultiprocessPiping, # This class instantiation is the Pipe, (with helpful functions) for this class to add its commands to
                logger : ChildLogging,
                printer : Callable,
                kp : float | int = constants.Settings.Calculations.PIDController.kp,
                ki : float | int = constants.Settings.Calculations.PIDController.ki,
                kd : float | int = constants.Settings.Calculations.PIDController.kd,
                PID_freq : float | int = constants.Settings.Calculations.PIDController.PID_freq,
                limits : tuple[int | float | None, int | float | None] = (None, None),
                enabled : bool = False
                ) -> None:
                
        
        self._define_settings()
        
        self.name : str = name

        self.input_reading : float | int = input_reading
        self.setpoint : float | int = setpoint 

        self.kp : float | int = kp  # Proportional gain
        self.ki : float | int = ki  # Integral gain
        self.kd : float | int = kd  # Derivative gain
        self.PID_freq : float | int = PID_freq  # Time step / frquency

        self.min_limit, self.max_limit = limits
        
        self.integral : float | int = 0 # Stores the integral current area under the curve (Initialized to 0)
        self.previous_error : float | int = 0 # Stores the previous error

        self.output_control : float | int = 0 # The thing we are controlling with the output of the PID

        self._enabled = enabled
        self.thread : threading.Thread

        self.printer : Callable = printer
        self.logger : ChildLogging = logger
        self.HandlerMultiprocessingPipe : MultiprocessPiping = HandlerMultiprocessingPipe

        self.t_last = 0

        self.recieve_attr = ['kp', 'ki', 'kd', 'setpoint', 'PID_freq', 'input_reading', 'enabled']
        self.send_attr = ['output_control']

        # Needed to be initialized before, for explaination see start_thread()
        self.thread = threading.Thread(target=self.timed_mainloop, daemon=True)

        self.GUI_Handler = GUIHandler(self)

    def _define_settings(self):
        """
        This is where the settings for the GUI Communicator is defined so it can be modified without
        changing the init when making child classes of GUI Communicator
        """
        self.settings = constants.Settings.Calculations.PIDController

        # Settings and what to describe them as in the display GUI
        self.setting_readouts : constants.Types.ReadoutsDict = {}
    
    def limiter(self) -> None:
        """
        Limits the control_output of the PID controller

        For some applications the PID controller has limits on the output, such as if using PWM
        Then the PWM signal is limited from 0 to 100%.
        """
        if not isinstance(self.min_limit, type(None)) and not isinstance(self.max_limit, type(None)):
            if self.output_control > self.max_limit:
                self.control = (self.output_control - self.max_limit) * self.PID_freq # Control to ensure that DC never gets set above 100
                #print("Check math, this should be max_limit: ", self.output_control + self.control * self.dt)
                self.output_control = self.max_limit
                
            elif self.output_control < self.min_limit:
                self.control = (self.output_control - self.min_limit) * self.PID_freq # Control to ensure that DC never gets set below 0
                #print("Check math, this should be min_limit: ", self.output_control + self.control * self.dt)
                self.output_control = self.min_limit

    def controller(self) -> None:
        """
        The actual math related to the PID controller, this calculates what the output_control should be 
        """

        error = self.setpoint - self.input_reading # Calculate the error from the desired setpoint to the current reading

        self.integral += error/self.PID_freq # Numeric approximation that the area under the curve is a sqaure, add the area to the integral
        derivative = (error - self.previous_error) * self.PID_freq # Numeric approximation that the derrivative is the linear line betewen the current and previous error

        self.control = self.kp * error + self.ki * self.integral + self.kd * derivative # Apply the PID controller equation 

        self.previous_error = error # Set prevous error to current error for next loop

        self.output_control += self.control/self.PID_freq  # update output control

    def mainloop(self) -> float | int:
        """
        The main loop of the PID controller

        The new input_reading is read into the loop
        Then the PID controller calculates the control to apply to the output
        Then it returns the output to be sent to the actuator

        Ensure this function is called at PID_freq
        """

        # Apply PID Control
        self.controller()
        
        # Check what PID wants to do is valid and within the limits
        self.limiter()

        return self.output_control
        
        
        
    def default_critical_parameters(self):
        """
        This function resets the control output and the integral to 0, even if in the settings it was saved differently
        This is because these parameters dont get ovveridden easily, and carry a lot of weight in what the PID does
        """
        self.integral = 0
        self.output_control = 0
    
    def start_thread(self):
        """
        Starts a thread to run the timed_mainloop for precise update rate / timing purposes
        """
        # Inialize the thread and tell it what to run
        self.thread = threading.Thread(target=self.timed_mainloop, daemon=True)

        # This is a class which allows management of threads, so that the thread with the condition
        # can be notified about anothers threads activity
        # Used with wait() and notify(), so which allows for a time.sleep using wait() that can be interrupted
        # by notify() to instantly close the thread and not have to wait for the wait to finish
        self.thread_condition = threading.Condition() 
        
        # Actually start running
        self.thread.start()

    def timed_mainloop(self):
        """
        This is the function to call with a different thread so that the PID is called at a very consistent timing
        WARNING: If this function is run with the main thread, then it will cause extreme lag in the program due to long time.sleep()'s
        """

        t_last = time.time()

        while self.enabled:
            #t_now = time.time()
            self.mainloop() # Perform all the PID calculations
            with self.thread_condition: # aquire condition
                self.thread_condition.wait(1/self.PID_freq - (time.time() % (1/self.PID_freq))) # Wait untill the next loop, or break out to close thread instantly using notify()
            #self.printer('Target time between loops: ', 1/self.PID_freq, 'Actual Time between loops: ', t_now - t_last)
            #t_last = t_now

    @property
    def enabled(self):
        """
        This is a property which adds a callback to the enabled change to stop / start the Thread automatically
        when enabled would be changed
        The actual storage of enabled is in self._enabled
        """
        return self._enabled

    @enabled.setter
    def enabled(self, value : bool):
        """
        Replaces the setattr for the enabled property
        """

        # Because GUI always sends updates, even if exactly the same as it already is
        # We only have to do anything if its different
        if self._enabled == (not value):
            
            # Update the new value
            self._enabled = value
            
            # If the PID controller was just enabled and the old thread is done running, then start another
            if self._enabled and not self.thread.is_alive():
                self.start_thread()
            
            # If the PID controller was just enabled and the old thread is still running, then warn the user about starting and stopping threads too quickly
            elif self._enabled and self.thread.is_alive():
                self.printer('PID Thread is still shutting down, do not disable and enable it so fast')
                self.logger.log(self.logger.WARNING, 'PID Thread is still shutting down, do not disable and enable it so fast')
                raise Exception('Thread still running, when another was started')

            # If the PID controller is disabled
            elif not self._enabled:
                # Instantly break the wait() so the thread finishes the mainloop and quits
                with self.thread_condition: # aquire condition
                    self.thread_condition.notify()

    @enabled.getter
    def enabled(self):
        """
        Replaces the gatattr for the enabled property
        """
        return self._enabled