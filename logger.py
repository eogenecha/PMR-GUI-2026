#---------------------------------------------------------------------------------------------------
#   logger.py contains all utility functions to do with logging 
#   for all child process and the main process
#   It uses a queue to read data from all processes
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------

import logging
import logging.handlers
import os

from datetime import datetime

from multiprocessing import Queue

import constants

#---------------------------------------------------------------------------------------------------
#   Main Process Loop
#---------------------------------------------------------------------------------------------------

def logger_process_loop(queue : Queue):

    def listener_configurer() -> tuple[str, logging.handlers.RotatingFileHandler]:
        """
        Configures the Listening Process
        """
        root_logger = logging.getLogger()
        name = constants.Settings.Logger.LOG_LOC + r'\log_' + str(datetime.now()).split('.')[0].replace(':', '_') + '.log'
        handler = logging.handlers.RotatingFileHandler(name, 'a', 0)
        logging_format = logging.Formatter('%(asctime)s %(processName)-10s %(levelname)-8s %(message)s')
        handler.setFormatter(logging_format)
        root_logger.addHandler(handler)

        return name, handler

    filename, handler = listener_configurer()

    logged_error = False

    while True:
        #print('logger here')
        try:
            record = queue.get() # Blocks untill we recieve something, no timeout
            if isinstance(record, type(None)):  # We send this as a sentinel to tell the listener to quit.
                break
            
            else:
                logged_error = True

            logger = logging.getLogger(record.name) # Gets the logger that sent the log
            logger.handle(record) # Handle the log from the logger that sent the log
        
        except Exception:
            import sys, traceback
            print('Problem:', file=sys.stderr)
            traceback.print_exc(file=sys.stderr)

    handler.close()

    if not logged_error:
        os.remove(filename)

            
    # ADD BOOL to say if anything recieved otherwise delete the file