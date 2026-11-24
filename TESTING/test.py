import dearpygui.dearpygui as dpg
import math
import time
import random
from collections import deque
import time
import threading

'''
# Create Window Popup
dpg.create_context()

with dpg.window(label="Delete Files", modal=True, show=False, tag="modal_id", no_title_bar=True):
    dpg.add_text("All those beautiful files will be deleted.\nThis operation cannot be undone!")
    dpg.add_separator()
    dpg.add_checkbox(label="Don't ask me next time")
    with dpg.group(horizontal=True):
        dpg.add_button(label="OK", width=75, callback=lambda: dpg.configure_item("modal_id", show=False))
        dpg.add_button(label="Cancel", width=75, callback=lambda: dpg.configure_item("modal_id", show=False))

with dpg.window(label="Tutorial"):
    dpg.add_button(label="Open Dialog", callback=lambda: dpg.configure_item("modal_id", show=True))

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()


#Linking Buttons and text together
dpg.create_context()

with dpg.value_registry():
    dpg.add_bool_value(default_value=True, tag="bool_value")
    dpg.add_string_value(default_value="Default string", tag="string_value")

with dpg.window(label="Tutorial"):
    dpg.add_checkbox(label="Radio Button1", source="bool_value")
    dpg.add_checkbox(label="Radio Button2", source="bool_value")

    dpg.add_input_text(label="Text Input 1", source="string_value")
    dpg.add_input_text(label="Text Input 2", source="string_value", password=True)

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()

# How to use Threading and Classes in DearPyGUI
dpg.create_context()

def add_start_stop_button(target: callable, parent: int | str = None, user_data: any = None):
    StartStopButton(target, parent, user_data)

class StartStopButton:
    def __init__(self, target: callable, parent: int | str = None, user_data: any = None):
        self.parent = parent or dpg.last_container()
        self.button = dpg.add_button(label="Start", parent=self.parent, callback=self.start_stop_callback)
        self.target = target
        self.user_data = user_data
        self.running = False

    def start_stop_callback(self):
        if not self.running:
            print(f"Started {self.user_data}")
            self.running = True
            thread = threading.Thread(target=self.target, args=(self,self.user_data), daemon=True)
            thread.start()
            dpg.set_item_label(self.button, "Stop")
        else:
            print(f"Stopped {self.user_data}")
            self.running = False
            dpg.set_item_label(self.button, "Start")

def run_task(self, user_data):
    while self.running:
        print(f"Running... {user_data}")
        time.sleep(1)

with dpg.window() as primary_window:
    dpg.add_text("Check the terminal for output")
    with dpg.group(horizontal=True):
        dpg.add_text("Task 1")
        add_start_stop_button(target=run_task, user_data="Task 1")
    with dpg.group(horizontal=True):
        dpg.add_text("Task 2")
        add_start_stop_button(target=run_task, user_data="Task 2")

dpg.set_primary_window(primary_window, True)
dpg.create_viewport(width=300, height=200, title="Multiple Start/Stop Buttons")
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()

# Plotting in DearPyGUI and creating new window
dpg.create_context()

def move_group(sender, app_data, user_data):
    group, window = user_data
    def close():
        dpg.move_item(group, parent=window)
        dpg.delete_item(new_window)
        dpg.show_item(sender)
    with dpg.window(on_close=close) as new_window:
        dpg.move_item(group, parent=new_window)    
    dpg.hide_item(sender)


with dpg.window() as main_window:

    with dpg.group() as my_group:
        with dpg.plot():
            dpg.add_plot_legend(location=dpg.mvPlot_Location_NorthEast)
            dpg.add_plot_axis(dpg.mvXAxis)
            with dpg.plot_axis(dpg.mvYAxis):
                dpg.add_line_series([0, 1, 2, 3, 4], [0, 3, 4, 1, 5], label="line1")
        
        with dpg.child_window(border=False, pos=(50,24), width=106, height=19): # The trick is you need to set the child window width and height to be exactly the size of the button. Any bigger and the extra space will cover the plot and prevent mouse inputs.
            dpg.add_button(label="Pop to window!", callback=move_group, user_data=(my_group, main_window))

dpg.set_primary_window(main_window, True)
dpg.create_viewport(title='Plot buttons', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()

# Real time plotting Example
dpg.create_context()

DEQUE_MAX_LEN = 200
data_x = deque(maxlen=DEQUE_MAX_LEN)
data_y = deque(maxlen=DEQUE_MAX_LEN)

def generate_data():
    data_x.append(time.time())
    data_y.append(math.sin(data_x[-1]) + random.uniform(-0.1, 0.1))
    return list(data_x), list(data_y)

def update_plot():
    updated_data_x, updated_data_y = generate_data()
    dpg.configure_item('line', x=updated_data_x, y=updated_data_y)
    if dpg.get_value("auto_fit_checkbox"):
        dpg.fit_axis_data("xaxis")

with dpg.window():
    with dpg.plot(height=400, width=500):
        dpg.add_plot_axis(dpg.mvXAxis, label="Time", tag="xaxis", time=True, no_tick_labels=True)
        dpg.add_plot_axis(dpg.mvYAxis, label="Amplitude", tag="yaxis")
        dpg.add_line_series([], [], tag='line', parent="yaxis")
        dpg.set_axis_limits("yaxis", -1.5, 1.5)
    dpg.add_checkbox(label="Auto-fit x-axis limits", tag="auto_fit_checkbox", default_value=True)

dpg.create_viewport(width=900, height=600, title='Updating plot data')
dpg.setup_dearpygui()
dpg.show_viewport()
while dpg.is_dearpygui_running():
    update_plot() # updating the plot directly from the running loop
    dpg.render_dearpygui_frame()
dpg.destroy_context()


# Have Code create code in runtime (Adding things like tabs etc..)
class GUI:
    def make_GUI(self, parent):
       
        with dpg.group(tag='input_group', parent=parent):
            for idx, number in enumerate(numbers):
                dpg.add_input_int(default_value=number, callback=update, user_data=idx)

test = GUI()

dpg.create_context()

numbers = [0, 0, 0, 0]

def update(_, app_data, user_data):
    numbers[user_data] = app_data

def remove():
    if len(numbers) > 1:
        numbers.pop()
        last_input = dpg.get_item_children('input_group',1)[-1]
        dpg.delete_item(last_input)

def add():
    numbers.append(0)
    dpg.add_input_int(parent='input_group', callback=update, user_data=len(numbers)-1)


with dpg.window() as primary_window:

    with dpg.group(horizontal=True):
        dpg.add_button(label='Add number', callback=add)
        dpg.add_button(label='Remove last number', callback=remove)
        dpg.add_button(label="Print numbers", callback=lambda: print(numbers))

    test.make_GUI(primary_window)

dpg.set_primary_window(primary_window, True)    
dpg.create_viewport(width=400, height=100, title="Data binding with list")  
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
'''
'''
dpg.create_context()

from LabJack_AIN import *

MAF_Sensor = LabJackAIN(1, 5, limits=[0, 100], test=True)

Thermocouple = LabJackAIN(1, 3, limits=[0, 100], test=True)

with dpg.window() as primary_window:
    with dpg.child_window() as child:
        MAF_Sensor.build_gui('MAF', child, tag_name='MAF')
        Thermocouple.build_gui('Thermocouple', child, tag_name='Thermocouple', simple=True)

dpg.set_primary_window(primary_window, True)    
dpg.create_viewport(width=400, height=100, title="Testing GUI")  
dpg.setup_dearpygui()
dpg.show_viewport()
while dpg.is_dearpygui_running():
    
    MAF_Sensor.get_AIN()
    MAF_Sensor.set_AIN()
    Thermocouple.get_AIN()
    Thermocouple.set_AIN()
    MAF_Sensor.update_readout_theme()
    dpg.render_dearpygui_frame()
    time.sleep(16/1000)
dpg.destroy_context()
'''
'''
import dearpygui.dearpygui as dpg

dpg.create_context()

def button_callback(sender, app_data):
    print(f"sender is: {sender}")
    print(f"app_data is: {app_data}")

with dpg.window(label="Tutorial"):
    dpg.add_drag_float(label="Print to Terminal", pos=[10, 10], tag='test', callback=button_callback)
    dpg.add_separator(pos=[100, 400])

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
'''
'''
dpg.create_context()

with dpg.theme() as blank_button_theme: # To make a button look like text
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, (0, 0, 0, 0))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (0, 0, 0, 0))
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (0, 0, 0, 0))

with dpg.window(width=600, height=400):                   
    with dpg.table(header_row=False):
        dpg.add_table_column()
        dpg.add_table_column()
        dpg.add_table_column()       
        with dpg.table_row():
            dpg.add_spacer()                 
            dpg.add_button(label="Username", width=-1)
            dpg.bind_item_theme(dpg.last_item(), blank_button_theme)        
            dpg.add_spacer()           
        with dpg.table_row():
            dpg.add_spacer()                 
            dpg.add_input_text(width=-1) 
            dpg.add_spacer()      

dpg.create_viewport(width=800, height=600, title="Spacing Using Tables")
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
'''
"""
import dearpygui.dearpygui as dpg
dpg.create_context()

def drag_cb(sender, app_data, user_data):
    # sender is btn_drag
    # app_data is btn_drag (value from drag_data)
    # do some configure(drawing_item), animation
    ...

def drop_cb(sender, app_data, user_data):
    # sender is group, app_data is btn_drag
    dpg.move_item(app_data, parent=sender)

with dpg.window():
    with dpg.group(horizontal=True):

        with dpg.group(width=300, drop_callback=drop_cb, payload_type="int"):  # user_data=??
            dpg.add_text("Group left")
            dpg.add_button(label="not drag this")

        with dpg.group(width=300, drop_callback=drop_cb, payload_type="int"):
            dpg.add_text("Group right")
            dpg.add_button(label="not drag this")
            btn_drag = dpg.add_button(label="drag me to another group then drop", drag_callback=drag_cb)

        with dpg.drag_payload(parent=btn_drag, drag_data=btn_drag, payload_type="int"):
            dpg.add_text("dragging a button")

            # parent=btn_drag     --> this playload will appear if dragged from the btn_drag
            # drag_data=btn_drag  --> btn_drag will be app_data in the above drag_cb and drop_cb
            # payload_type="int"  --> btn_drag is an int, specified in this playload and drop target - two group above

dpg.create_viewport()
dpg.setup_dearpygui()
dpg.show_viewport()
while dpg.is_dearpygui_running():
    dpg.render_dearpygui_frame()
dpg.destroy_context()
"""
"""
import dearpygui.dearpygui as dpg

dpg.create_context()

def change_text(sender, app_data):
    dpg.set_value("text_item", f"Mouse Button: {app_data[0]}, Down Time: {app_data[1]} seconds")

with dpg.handler_registry():
    dpg.add_mouse_down_handler(callback=change_text)

with dpg.window(width=500, height=300):
    dpg.add_text("Press any mouse button", tag="text_item")

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""

"""
import dearpygui.dearpygui as dpg

dpg.create_context()

def change_text(sender, app_data):
    dpg.set_value("text item", f"Mouse Button ID: {app_data}")

def visible_call(sender, app_data):
    print("I'm visible")

with dpg.item_handler_registry(tag="widget handler") as handler:
    dpg.add_item_clicked_handler(callback=change_text)
    dpg.add_item_visible_handler(callback=visible_call)

with dpg.window(width=500, height=300):
    dpg.add_text("Click me with any mouse button", tag="text item")
    dpg.add_text("Close window with arrow to change visible state printing to console", tag="text item 2")

# bind item handler registry to item
dpg.bind_item_handler_registry("text item", "widget handler")
dpg.bind_item_handler_registry("text item 2", "widget handler")

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
import dearpygui.dearpygui as dpg
dpg.create_context()

def _callback(s, a, u):
    print(s)
    print(a)
    print(u)

    print(dpg.get_item_configuration(s))
    print(dpg.get_item_info(s))

with dpg.window(width=500, height=300):
    dpg.add_input_text(label="Enter text", tag="text item", callback=_callback)

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
import sys
# adding the GUI base path to the path so it can find all the imports
sys.path.append("c:/Users/tommy/OneDrive/Carleton/Fourth Year - Year 1/MAAE 4907/Project/VSCode/GUI Update/")

import dearpygui.dearpygui as dpg
dpg.create_context()
from resources.GUI import GUI_constants

with dpg.window():
    drag = dpg.add_drag_float(label='hi')
    dpg.bind_item_theme(drag, GUI_constants.THEME_DRAG_RED)
    drag = dpg.add_drag_float(label='default')
    drag = dpg.add_drag_float(label='default')
    dpg.bind_item_theme(drag, GUI_constants.THEME_DRAG)

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
print('%.3f' % (random.random()*0.1))

from itertools import product

print([''.join(p) for p in product('10', repeat=5)])
"""
"""
import dearpygui.dearpygui as dpg

dpg.create_context()

def callback(sender, app_data):
    print('OK was clicked.')
    print("Sender: ", sender)
    print("App Data: ", app_data)

def cancel_callback(sender, app_data):
    print('Cancel was clicked.')
    print("Sender: ", sender)
    print("App Data: ", app_data)

dpg.add_file_dialog(
    directory_selector=True, show=False, callback=callback, tag="file_dialog_id",
    cancel_callback=cancel_callback, width=700 ,height=400)

with dpg.window(label="Tutorial", width=800, height=300):
    dpg.add_button(label="Directory Selector", callback=lambda: dpg.show_item("file_dialog_id"))

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
import dearpygui.dearpygui as dpg

dpg.create_context()

def callback(sender, app_data, user_data):
    print("Sender: ", sender)
    print("App Data: ", app_data)

with dpg.file_dialog(directory_selector=False, show=False, callback=callback, id="file_dialog_id", width=700 ,height=400):
    dpg.add_file_extension(".*")
    dpg.add_file_extension("", color=(150, 255, 150, 255))
    dpg.add_file_extension("Source files (*.cpp *.h *.hpp){.cpp,.h,.hpp}", color=(0, 255, 255, 255))
    dpg.add_file_extension(".h", color=(255, 0, 255, 255), custom_text="[header]")
    dpg.add_file_extension(".py", color=(0, 255, 0, 255), custom_text="[Python]")

with dpg.window(label="Tutorial", width=800, height=300):
    dpg.add_button(label="File Selector", callback=lambda: dpg.show_item("file_dialog_id"))

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
x = str(['COM0', 'COM1', 'COM2', 'COM3'])
print(x)
print(x.strip('[]'))
y = tuple(int(port.strip('\'').split('COM')[-1]) for port in x.strip('[]').split(','))
print(y)

print(bool('d'))
"""

"""
import dearpygui.dearpygui as dpg
from math import sin, cos

dpg.create_context()

sindatax = []
sindatay = []
for i in range(0, 500):
    sindatax.append(i / 1000)
    sindatay.append(0.5 + 0.5 * sin(50 * i / 1000))

def update_series():

    cosdatax = []
    cosdatay = []
    for i in range(0, 500):
        cosdatax.append(i / 1000)
        cosdatay.append(0.5 + 0.5 * cos(50 * i / 1000))
    dpg.set_value('series_tag', [cosdatax, cosdatay])
    dpg.set_item_label('series_tag', "0.5 + 0.5 * cos(x)")

    print(cosdatax, "\nDECMATED: ", cosdatax[::2])

    print(dpg.get_axis_limits(axis))
    print(dpg.get_item_rect_size(plot))
    print(dpg.get_axis_limits(dpg.get_item_children(dpg.get_item_parent(dpg.get_item_parent(series)))[1][0])) # Get the X Axis identifier for the series by going back by series->yaxis->plot->xaxis

    

with dpg.window(label="Tutorial", tag="win"):
    dpg.add_button(label="Update Series", callback=update_series)
    # create plot
    with dpg.plot(label="Line Series", height=400, width=400) as plot:
        # optionally create legend
        dpg.add_plot_legend()

        # REQUIRED: create x and y axes
        axis = dpg.add_plot_axis(dpg.mvXAxis, label="x")
        dpg.add_plot_axis(dpg.mvYAxis, label="y", tag="y_axis")

        # series belong to a y axis
        series = dpg.add_line_series(sindatax, sindatay, label="0.5 + 0.5 * sin(x)", parent="y_axis", tag="series_tag")



dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""
"""
''' Plot Decimation Code
                sample_skip = False
                if len(x_data) + 1 < relative_time_x // (1/update_rate):# Check if sample was skipped, by checking the index of the array it should fall in is one more than the length since the amount of time between samples is the update rate, so integer divide by the udpate rate to find its position
                    # Assume that a sample was skipped due to lag
                    #self.GUI_Element.printer("Lag Detected, filling in missing samples")
                    #sample_skip = True
                    #self.GUI_Element.printer("\nOld xdata: ", x_data, "\n Old Y Data", y_data)

                    if len(x_data): # If on startup skipped samples, then no samples existed before so need to check
                        y1 = y_data[-1]
                        x1 = x_data[-1]
                        x_data_offset = x_data[0] # When starts deleting data off the side of the plot, needs to keep track of the zero offset
                    else:
                        y1 = 0
                        x1 = 0
                        x_data_offset = 0
                    # For each sample missed add it back
                    
                    for i in range(round((relative_time_x - x_data_offset) // (1/update_rate) - len(x_data)), 0, -1): # Find number of samples skipped
                        skipped_time = (relative_time_x) - i*(1/update_rate)
                        x_data.append(skipped_time)
                        y_data.append(y1 + ((new_y_data - y1)/(relative_time_x - x1)) * (skipped_time - x1)) # Linear Interpolate missing data
                        
                        #self.GUI_Element.printer("Filling in Sample (x, y): ", i, skipped_time, y1 + ((new_y_data - y1)/(relative_time_x - x1)) * (skipped_time - x1))

                # append new values to plot
                #print('Attribute and what its set to: ', (attribute, getattr(self.GUI_Element, attribute)))

                x_data.append(relative_time_x)
                y_data.append(new_y_data)
                
                #if sample_skip:
                #    self.GUI_Element.printer("\nNew xdata: ", x_data, "\n New Y Data", y_data)
                #print(self.tag_plot_series[plot_label + series_name])
                #print(self.tag_plot_series)
                
                # Reduce the number of rendered points depending on the current zoom state of the plot
                # Get the plot x limits (Current zoom)
                x_axis_label = dpg.get_item_children(dpg.get_item_parent(dpg.get_item_parent(self.tag_plot_series[plot_label + series_name])))[1][0] # type: ignore # Get the X Axis identifier for the series by going back by series->yaxis->plot->xaxis

                x_lim_low, x_lim_high = dpg.get_axis_limits(x_axis_label)
                #self.GUI_Element.printer("Axis limits", x_lim_low, x_lim_high)

                if x_lim_high - x_lim_low > 100//update_rate: # Only really need to decimate when larger than the plot pixel width (But on startup plot size returns 0, so cant get it right away)
                    # Get the plot width in pixels
                    plot_size_x, plot_size_y = dpg.get_item_rect_size(self.tag_plots[plot_label])
                    plot_size_x = 100
                    #self.GUI_Element.printer("Plot Size", plot_size_x)

                    if isinstance(plot_size_x, int): 
                        # Decimate the number of points in the plot to only display 1 point per pixel
                        #self.GUI_Element.printer("X Limits (Low, High)", x_lim_low, x_lim_high)
                        x_sample_low, x_sample_high = max(int(x_lim_low*update_rate), 0), int(x_lim_high*update_rate)
                        #self.GUI_Element.printer("X Samples (Low, High)", x_sample_low, x_sample_high)

                        decimation_factor = max(round((x_sample_high - x_sample_low)/plot_size_x), 1)

                        #self.GUI_Element.printer("Decimation Factor", decimation_factor)

                        #print("X Data: ", x_data, "Sliced Data: ", list(itertools.islice(x_data, x_sample_low, x_sample_high)), "Decimated Data: " , list(itertools.islice(x_data, x_sample_low, x_sample_high))[::decimation_factor])
                        if decimation_factor > 1:
                            #dpg.configure_item(self.tag_plot_series[plot_label + series_name], x=list(x_data)[::decimation_factor], y=list(y_data)[::decimation_factor]) # Basic Resampling
                            


                            x = np.array(x_data, order='C')
                            y = np.array(y_data, order='C')
                            
                            filter_type = 'avg'

                            if filter_type == 'maxmin':
                                y_resample = np.array([(max(group), min(group)) for group in zip(*(y[num:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor*2] for num in range(decimation_factor*2)))], order='C').ravel()
                                x_resample = np.ascontiguousarray(x[:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor])
                            elif filter_type == 'avg':
                                y_resample = sum(y[num:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for num in range(decimation_factor)) / decimation_factor
                                x_resample = np.ascontiguousarray(x[:len(y)//(decimation_factor) * decimation_factor:decimation_factor])
                            elif filter_type == 'gaussian':
                                var = 1
                                mean = 0

                                if decimation_factor%2 == 0:
                                    num_points = decimation_factor + 1
                                else:
                                    num_points = decimation_factor + 2
                                
                                step = 4/(num_points - 1)

                                gaussian_locations = [-2 + j*step for j in range(num_points)]
                                coeffs = np.array([1/math.sqrt(2*math.pi*var)*math.e**(-(x-mean)**2/(2*var)) for x in gaussian_locations])
                                coeffs = coeffs * 1/sum(coeffs) # range(int(-num_skipped/2), int(num_skipped/2) + 1, 1)]
                                #print(coeffs, np.shape(coeffs))

                                #print([np.shape(np.array(group)) for group in zip(*(y[x:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for x in range(decimation_factor)))])

                                y_resample = np.array([np.sum(coeffs * np.array(group)) for group in zip(*(y[num:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for num in range(num_points)))], order='C')
                                x_resample = np.ascontiguousarray(x[:len(y)//(decimation_factor) * decimation_factor:decimation_factor])
                            else:
                                y_resample = np.ascontiguousarray(y[:len(y)//(decimation_factor) * decimation_factor:decimation_factor])
                                x_resample = np.ascontiguousarray(x[:len(y)//(decimation_factor) * decimation_factor:decimation_factor])

                            dpg.configure_item(self.tag_plot_series[plot_label + series_name], x=x_resample, y=y_resample)
                            
                        else:
                            dpg.configure_item(self.tag_plot_series[plot_label + series_name], x=list(x_data), y=list(y_data))
                    else:
                        self.GUI_Element.printer(plot_label,"Plot does not exist to update")
                        self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, plot_label, "Plot does not exist to update")
                else: # just use the raw data
                '''
import numpy as np
import scipy as sp
import timeit


def minmax():
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    decimation_factor = 3

    #print('MaxMin: ')

    #temp_decimated_array = np.array([y[num:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor*2] for num in range(decimation_factor*2)]).transpose()
    #print(temp_decimated_array)
    #final_array = np.empty((np.size(temp_decimated_array, axis=0)*2), dtype=np.float64)
    #final_array[0::2] = temp_decimated_array.min(axis=1)
    #final_array[1::2] = temp_decimated_array.max(axis=1)

    #print(final_array)

    #print(np.array([[y[num:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor*2].min(), y[num:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor*2].max()] for num in range(decimation_factor*2)]).ravel())

    final_array = np.array([(max(group), min(group)) for group in zip(*(y[x:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor*2] for x in range(decimation_factor*2)))]).ravel()
    x_final = x[:len(y)//(decimation_factor*2) * decimation_factor*2:decimation_factor]
    #print(x_final)


def avg():
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    decimation_factor = 3
    #print('Average: ')
    #temp_decimated_array = [y[num:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for num in range(decimation_factor)]
    #print(temp_decimated_array)
    final_array = sum(y[x:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for x in range(decimation_factor)) / decimation_factor

def fourier():
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    decimation_factor = 3
    final_array = sp.signal.resample(y, len(y)//decimation_factor)

def gaussian():
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    decimation_factor = 3

    var = 1
    mean = 0

    if decimation_factor%2 == 0:
        num_points = decimation_factor + 1
    else:
        num_points = decimation_factor + 2
    
    step = 4/(num_points - 1)

    gaussian_locations = [-2 + j*step for j in range(num_points)]
    coeffs = np.array([1/math.sqrt(2*math.pi*var)*math.e**(-(x-mean)**2/(2*var)) for x in gaussian_locations])
    coeffs = coeffs * 1/sum(coeffs) # range(int(-num_skipped/2), int(num_skipped/2) + 1, 1)]
    #print(coeffs, np.shape(coeffs))

    #print([np.shape(np.array(group)) for group in zip(*(y[x:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for x in range(decimation_factor)))])
    y_resample = np.array([np.sum(coeffs * np.array(group)) for group in zip(*(y[num:len(y)//(decimation_factor) * decimation_factor:decimation_factor] for num in range(num_points)))], order='C')

    print(y_resample)

def old():
    '''
    x = list(x_data)
    y = list(y_data)
    resampled_rate = update_rate/decimation_factor
    
    desampled_x = []
    desampled_y = []

    # Max Min Finding: Go through the array and resample and max/min alternating when the resampled array combines multiple points, while carrying over the other to the next sample
    # Averaging: Averages the Desampled Points
    # Gaussian: Use a Gaussian filter to smooth the decimated points weighted by adjacent points
    i = 0
    num_merged = 0
    var = 1
    mean = 0
    filter_type = 'maxmin'
    maxmin = True # Flips between taking the max and the min
    subtract_offset = 0
    gaussian_offset = 0

    while i < len(x):
        
        if i - num_merged > round(x[i] * resampled_rate): # If skips a sample
            
            if filter_type == 'maxmin':
                y_max = y[i]
                y_min = y[i]
            else:
                y_merged = 0
            
            x_merged = 0

            num_skipped = i - num_merged - round(x[i] * resampled_rate)
            #self.GUI_Element.printer("Number of samples Skipped: ", num_skipped)
            #self.GUI_Element.printer("Old X and Y: ", x[i-num_skipped:i+1], y[i-num_skipped:i+1])
            
            if filter_type == 'gaussian':
                
                if num_skipped < 2:
                    subtract_offset = 2 - num_skipped
                    num_skipped = 2
                    
                elif num_skipped % 2 == 1:
                    subtract_offset = 1
                    num_skipped += 1 # Add an offset for even merges since want odd number of points on gaussian so can have a middle point
                
                #var = num_skipped
                step = 4/(num_skipped)

                gaussian_locations = [-2 + j*step for j in range(num_skipped + 1)]
                coeffs = [1/math.sqrt(2*math.pi*var)*math.e**(-(x-mean)**2/(2*var)) for x in gaussian_locations]# range(int(-num_skipped/2), int(num_skipped/2) + 1, 1)]
                self.GUI_Element.printer("Gaussian Coeffs, locations: ", coeffs, gaussian_locations)
            
            for num in range(num_skipped + 1): # Find number of samples skipped
                if filter_type == 'maxmin':
                    y_max = max(y_max, y[i-num])
                    y_min = min(y_min, y[i-num])

                elif filter_type == 'average':
                    y_merged += y[i-num]
                elif filter_type == 'gaussian':
                    if i - int(num_skipped/2) + num < len(x): # Prevent array out of bounds
                        y_merged += coeffs[num]*y[i - int(num_skipped/2) + num] # pyright: ignore[reportPossiblyUnboundVariable]
                
                x_merged += x[i-num]
            
            x_merged = x_merged/(num_skipped + 1) # Average the points skipped to find new y value
            

            if filter_type == 'average':
                y_merged = y_merged/(num_skipped + 1)
            elif subtract_offset and filter_type == 'gaussian':
                num_skipped -= subtract_offset

            i += num_skipped
            num_merged += num_skipped
            
        else:
            y_merged = y[i]
            x_merged = x[i]

            if filter_type == 'maxmin':
                y_max = y[i]
                y_min = y[i]
        
        i += 1

        if filter_type == 'maxmin':
            desampled_x = desampled_x + [x_merged, x_merged]
            desampled_y = desampled_y + [y_min, y_max]

        else:
            desampled_x.append(x_merged)
            desampled_y.append(y_merged)


        #self.GUI_Element.printer("New X and Y: ", x_avg, y_extreme)

    dpg.configure_item(self.tag_plot_series[plot_label + series_name], x=desampled_x, y=desampled_y)
    '''
    x = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    decimation_factor = 3
    update_rate = 1
    resampled_rate = update_rate/decimation_factor

    desampled_x = []
    desampled_y = []

    # Max Min Finding: Go through the array and resample and max/min alternating when the resampled array combines multiple points, while carrying over the other to the next sample
    # Averaging: Averages the Desampled Points
    # Gaussian: Use a Gaussian filter to smooth the decimated points weighted by adjacent points
    i = 0
    num_merged = 0
    var = 1
    mean = 0
    filter_type = 'maxmin'
    maxmin = True # Flips between taking the max and the min
    subtract_offset = 0
    gaussian_offset = 0

    while i < len(x):
        
        if i - num_merged > round(x[i] * resampled_rate): # If skips a sample
            
            if filter_type == 'maxmin':
                y_max = y[i]
                y_min = y[i]
            else:
                y_merged = 0
            
            x_merged = 0

            num_skipped = i - num_merged - round(x[i] * resampled_rate)
            #self.GUI_Element.printer("Number of samples Skipped: ", num_skipped)
            #self.GUI_Element.printer("Old X and Y: ", x[i-num_skipped:i+1], y[i-num_skipped:i+1])
                     
            for num in range(num_skipped + 1): # Find number of samples skipped
                if filter_type == 'maxmin':
                    y_max = max(y_max, y[i-num])
                    y_min = min(y_min, y[i-num])

                elif filter_type == 'average':
                    y_merged += y[i-num]
                elif filter_type == 'gaussian':
                    if i - int(num_skipped/2) + num < len(x): # Prevent array out of bounds
                        y_merged += coeffs[num]*y[i - int(num_skipped/2) + num] # pyright: ignore[reportPossiblyUnboundVariable]
                
                x_merged += x[i-num]
            
            x_merged = x_merged/(num_skipped + 1) # Average the points skipped to find new y value
            

            if filter_type == 'average':
                y_merged = y_merged/(num_skipped + 1)
            elif subtract_offset and filter_type == 'gaussian':
                num_skipped -= subtract_offset

            i += num_skipped
            num_merged += num_skipped
            
        else:
            y_merged = y[i]
            x_merged = x[i]

            if filter_type == 'maxmin':
                y_max = y[i]
                y_min = y[i]
        
        i += 1

        if filter_type == 'maxmin':
            desampled_x = desampled_x + [x_merged, x_merged]
            desampled_y = desampled_y + [y_min, y_max]

        else:
            desampled_x.append(x_merged)
            desampled_y.append(y_merged)


        #self.GUI_Element.printer("New X and Y: ", x_avg, y_extreme)

#print('MinMax: ', timeit.timeit(minmax, number=1000))
#print('Avg: ', timeit.timeit(avg, number=1000))
#print('Fourier: ', timeit.timeit(fourier, number=1000))
#print('Gaussian: ', timeit.timeit(gaussian, number=1000))
#print('Old: ', timeit.timeit(old, number=1000))

gaussian()
"""
"""
import numpy as np
import timeit
number = 10000

target_deque = deque([np.random.random()*10 for i in range(number)])

def convert_to_numpy_list():
    maxval = target_deque[0]
    minval = target_deque[0]

    arr = np.empty(number, order='C')

    for i in range(number):
        val = target_deque[i]
        arr[i] = val
        if val > maxval:
            maxval = val
        if val < minval:
            minval = val

def convert_to_numpy_list_direct():

    arr = np.array(target_deque, order='C')
    arr.max()
    arr.min()

def convert_to_list_direct():

    arr = list(target_deque)
    max(arr)
    min(arr)

def minmax_deque_direct():
    max(target_deque)
    min(target_deque)

def generator_to_list():

    arr = [x for x in target_deque]
    max(arr)
    min(arr)

print(timeit.timeit(convert_to_numpy_list, number=100))
print(timeit.timeit(convert_to_numpy_list_direct, number=100))
print(timeit.timeit(convert_to_list_direct, number=100))
print(timeit.timeit(generator_to_list, number=100))
print(timeit.timeit(minmax_deque_direct, number=100))
"""
"""
# Real time plotting Example
dpg.create_context()

DEQUE_MAX_LEN = 200
data_x = deque(maxlen=DEQUE_MAX_LEN)
data_y = deque(maxlen=DEQUE_MAX_LEN)

def generate_data():
    data_x.append(time.time())
    data_y.append(math.sin(data_x[-1]) + random.uniform(-0.1, 0.1))
    return list(data_x), list(data_y)

def update_plot():
    updated_data_x, updated_data_y = generate_data()
    dpg.configure_item('line', x=updated_data_x, y=updated_data_y)
    if dpg.get_value("auto_fit_checkbox"):
        dpg.fit_axis_data("xaxis")
        print(dpg.get_axis_limits("xaxis"))

with dpg.window():
    with dpg.plot(height=400, width=500):
        dpg.add_plot_axis(dpg.mvXAxis, label="Time", tag="xaxis", time=True, no_tick_labels=True)
        dpg.add_plot_axis(dpg.mvYAxis, label="Amplitude", tag="yaxis")
        dpg.add_line_series([], [], tag='line', parent="yaxis")
        dpg.set_axis_limits("yaxis", -1.5, 1.5)
    dpg.add_checkbox(label="Auto-fit x-axis limits", tag="auto_fit_checkbox", default_value=True)

dpg.create_viewport(width=900, height=600, title='Updating plot data')
dpg.setup_dearpygui()
dpg.show_viewport()
while dpg.is_dearpygui_running():
    update_plot() # updating the plot directly from the running loop
    dpg.render_dearpygui_frame()
dpg.destroy_context()
"""
"""
dpg.create_context()

with dpg.window(label="Tutorial", width=1000, height=800):
    with dpg.group(horizontal=True):
        dpg.add_button(label="unlock x limits", callback=lambda: dpg.set_axis_limits_auto("x_axis"))
        dpg.add_button(label="unlock y limits", callback=lambda: dpg.set_axis_limits_auto("y_axis"))
        #dpg.add_button(label="unlock y2 limits", callback=lambda: dpg.set_axis_limits_auto("y_axis_2"))
        dpg.add_button(label="print limits x", callback=lambda: print(dpg.get_axis_limits("x_axis")))
        dpg.add_button(label="print limits y", callback=lambda: print(dpg.get_axis_limits("y_axis")))
        #dpg.add_button(label="print limits y2", callback=lambda: print(dpg.get_axis_limits("y_axis_2")))
        dpg.add_button(label="lock x limits", callback=lambda: dpg.set_axis_limits("x_axis", *dpg.get_axis_limits("x_axis")))
        dpg.add_button(label="lock y limits", callback=lambda: dpg.set_axis_limits("y_axis", *dpg.get_axis_limits("y_axis")))
        #dpg.add_button(label="lock y2 limits", callback=lambda: dpg.set_axis_limits("y_axis_2", *dpg.get_axis_limits("y_axis_2")))
        
        dpg.add_button(label="axis config", callback=lambda: print(dpg.get_item_info("y_axis"), dpg.get_item_configuration("y_axis")))
        dpg.add_button(label="axis config2", callback=lambda: print(dpg.get_item_info("y_axis_2"), dpg.get_item_configuration("y_axis_2")))

        dpg.add_button(label="manually unlock y limits", callback=lambda: dpg.configure_item("y_axis", lock_min=False, lock_max=False))

    with dpg.plot(label="Bar Series", height=-1, width=-1):
        dpg.add_plot_legend()

        # create x axis
        dpg.add_plot_axis(dpg.mvXAxis, label="Student", no_gridlines=True, tag="x_axis")
        #dpg.set_axis_limits(dpg.last_item(), 9, 33)
        dpg.set_axis_ticks(dpg.last_item(), (("S1", 11), ("S2", 21), ("S3", 31)))

        # create y axis
        dpg.add_plot_axis(dpg.mvYAxis2, label="Score", tag="y_axis")
        #dpg.set_axis_limits("y_axis", 0, 110)


        # add series to y axis
        dpg.add_bar_series([10, 20, 30], [100, 75, 90], label="Final Exam", weight=1, parent="y_axis")
        dpg.add_bar_series([11, 21, 31], [83, 75, 72], label="Midterm Exam", weight=1, parent="y_axis")
        dpg.add_bar_series([12, 22, 32], [42, 68, 23], label="Course Grade", weight=1, parent="y_axis")
        
        # create y axis 2
        dpg.add_plot_axis(dpg.mvYAxis, label="Test", tag="y_axis_2")
        '''
        dpg.set_axis_limits("y_axis_2", 0, 160)

        # add series to y axis
        dpg.add_bar_series([10, 20, 30], [120, 90, 90], label="Final Exam", weight=1, parent="y_axis_2")
        dpg.add_bar_series([11, 21, 31], [12, 58, 100], label="Midterm Exam", weight=1, parent="y_axis_2")
        dpg.add_bar_series([12, 22, 32], [60, 68, 45], label="Course Grade", weight=1, parent="y_axis_2")
        '''

dpg.create_viewport(title='Custom Title', width=1200, height=1000)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()

"""
"""
import dearpygui.dearpygui as dpg

dpg.create_context()

def callback(sender, app_data, user_data):
    print("Sender: ", sender)
    print("App Data: ", app_data)

with dpg.file_dialog(directory_selector=False, show=False, callback=callback, id="file_dialog_id", width=700 ,height=400):
    dpg.add_file_extension(".*")
    dpg.add_file_extension("", color=(150, 255, 150, 255))
    dpg.add_file_extension("Source files (*.cpp *.h *.hpp){.cpp,.h,.hpp}", color=(0, 255, 255, 255))
    dpg.add_file_extension(".h", color=(255, 0, 255, 255), custom_text="[header]")
    dpg.add_file_extension(".py", color=(0, 255, 0, 255), custom_text="[Python]")

with dpg.window(label="Tutorial", width=800, height=300):
    dpg.add_button(label="File Selector", callback=lambda: dpg.show_item("file_dialog_id"))

dpg.create_viewport(title='Custom Title', width=800, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
"""

command_to_execute = [(0, 14, 12, 10, 2003, 2, 8, 6, 7006, 4, 7004, 2800), (7.765539862812462, 91.46896773023371, 4.613713308862515, 5.689228421628196, 1, 3.5101888976954, 4.855418701468426, 3.4796050362962196, 41.307148553826664, 7.951936425592461, 62.33238777733856, 7660430)]
commands = list(zip(command_to_execute[0], command_to_execute[1]))
print(commands)
