import dearpygui.dearpygui as dpg
import time
from labjack import ljm
import numpy as np
import serial
import struct
import crcmod
import threading
import datetime

dpg.create_context()

class DPG_tools:
    """ This class does not do anything, just stores stuff thats useful
    """
    def window_popup():
        with dpg.window(label="Delete Files", modal=True, show=False, tag="modal_id", no_title_bar=True):
            dpg.add_text("All those beautiful files will be deleted.\nThis operation cannot be undone!")
            dpg.add_separator()
            dpg.add_checkbox(label="Don't ask me next time")
            with dpg.group(horizontal=True):
                dpg.add_button(label="OK", width=75, callback=lambda: dpg.configure_item("modal_id", show=False))
                dpg.add_button(label="Cancel", width=75, callback=lambda: dpg.configure_item("modal_id", show=False))

class LabJack_Motor_PWM:

    def __init__(self, parent, **kwargs):        
        
        # Position
        self.parent = parent or dpg.last_container()

        self.ROW_START = kwargs.get("ROW", 0)
        self.COL_START = kwargs.get("COL", 0)
        
        self.DIO_NUM_PWM = str(kwargs.get("DIO_PWM", 6))
        self.DIO_NUM_Enable = str(kwargs.get("DIO_EN", 5))
        self.DIO_NUM_Dir  = str(kwargs.get("DIO_DIR", 4))

        self.Duty_Cycle = 50
        self.Frequency = 10

        self.Motor_Enable = 0
        self.Motor_Dir = 0
        self.RPM = 10
        self.Switch_Position_Default = "11001111"
        self.Switch_Position = "11001111"
        self.DIO_Value = 0

        self.CLOCK_DVISORS = [1, 2, 4, 8, 16, 32, 64, 256] #Valid Clock Divider settings
        self.CLOCK_SPEED = 100*10**6 # 100MHz Clock
        self.MAX_RPM = 1000
        self.MIN_RPM = 1
        self.PPR_LUT = {
            0b1111: 200,
            0b0111: 400,
            0b1011: 800,
            0b0011: 1600,
            0b1101: 3200,
            0b0101: 6400,
            0b1001: 12800,
            0b0001: 25600,
            0b1110: 1000,
            0b0110: 2000,
            0b1010: 4000,
            0b0010: 5000,
            0b1100: 8000,
            0b0100: 10000,
            0b1000: 20000,
            0b0000: 25000,
        }
        self.CURRENT_MAX = 0b000
        
        self.Switch_Options = []

        for i in range(2**8):
            self.Switch_Options.append(format(i, '#08b').split('b')[1])

        # Initializing Variable Types
        self.Duty_Cycle_entry = dpg.add_drag_float(label="Duty Cycle", parent=self.parent, default_value=self.Duty_Cycle, min_value=0, max_value=100, clamped=True, callback=None, tag="Duty_Cycle_Entry")

        self.Frequency_entry = dpg.add_drag_float(label="Frequency", parent=self.parent, default_value=self.Frequency, min_value=0, max_value=100, clamped=True, tag="Frequency_Entry")

        self.RPM_entry = dpg.add_drag_float(label="RPM", parent=self.parent, default_value=self.RPM, min_value=self.MIN_RPM, max_value=self.MAX_RPM, clamped=True, tag="RPM_Entry")

        self.Switch_Position_entry = dpg.add_input_text(label="Switch Position", parent=self.parent, default_value=self.Switch_Position_Default, decimal=True, callback=self.valid_switch_entry, on_enter=True, tag="Switch_Entry")
        with dpg.window(label="Invalid Switch Entry", modal=True, show=False, tag="SW_Entry_Popup", no_title_bar=True):
            dpg.add_text("Switch Position Entry Invalid.\nUse 1 for ON and 0 for OFF.")
            dpg.add_separator()
            dpg.add_button(label="OK", width=75, callback=self.valid_switch_entry_popup)
        
        print(self.Duty_Cycle_entry)
        print(dpg.get_value(self.Duty_Cycle_entry))

    def valid_switch_entry(self, entry):
        if entry not in self.Switch_Options:
            dpg.configure_item("SW_Entry_Popup", show=True)
            

    def valid_switch_entry_popup(self):
        dpg.configure_item("SW_Entry_Popup", show=False)
        dpg.set_value("Switch_Entry", self.Switch_Position_Default)
        

with dpg.window(label="PWM", width =500, height=500) as primary_window:
    with dpg.group() as PWM_Section:
        PD = LabJack_Motor_PWM(parent=PWM_Section)    
    
dpg.set_primary_window(primary_window, True)    
dpg.create_viewport(width=1000, height=1000, title="Test")  
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()