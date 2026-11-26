#---------------------------------------------------------------------------------------------------
#   GUI building functions contain functions for building the GUI base, as well as adding GUI 
#   elements with a common GUI, just with different values
#   
#   For example, when creating a plot, each GUI element does not need its own plotting function
#   instead, a single plotting function is in here, and they just add thier data to it
#---------------------------------------------------------------------------------------------------

#---------------------------------------------------------------------------------------------------
#   Imports
#---------------------------------------------------------------------------------------------------
from __future__ import annotations

import dearpygui.dearpygui as dpg
from resources.GUI import GUI_constants
from collections import deque

from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from resources.GUI.GUI_element import GUIElement

import time
import itertools
import constants
import math
import numpy as np

TagDict = constants.Types.TagDict
AlertDict = constants.Types.AlertDict
LookupDict = constants.Types.LookupDict
PlotDataDict = constants.Types.PlotDataDict
ReadoutsDict = constants.Types.ReadoutsDict
LimitDataDict = constants.Types.LimitDataDict
SerialLookupDict = constants.Types.SerialLookupDict
SeriesDataDict = constants.Types.SeriesDataDict
HandlerLookupDict = constants.Types.HandlerLookupDict

# Constants to help navigate SeriesDataDicts and ReadoutsDict to remember what indexes refer to what
SERIESDATADICT_Y_DATA = constants.Types.SERIESDATADICT_Y_DATA
SERIESDATADICT_X_DATA = constants.Types.SERIESDATADICT_X_DATA
SERIESDATADICT_Y_AXIS_UNIT = constants.Types.SERIESDATADICT_Y_AXIS_UNIT
SERIESDATADICT_Y_AXIS_LABEL = constants.Types.SERIESDATADICT_Y_AXIS_LABEL
SERIESDATADICT_ATTRIBUTE = constants.Types.SERIESDATADICT_ATTRIBUTE

READOUTSDICT_CONFIG = constants.Types.READOUTSDICT_CONFIG 
READOUTSDICT_TYPE = constants.Types.READOUTSDICT_TYPE
READOUTSDICT_UNIT = constants.Types.READOUTSDICT_UNIT
READOUTSDICT_UNIT_DESCRIPTOR = constants.Types.READOUTSDICT_UNIT_DESCRIPTOR
READOUTSDICT_HOVER = constants.Types.READOUTSDICT_HOVER
READOUTSDICT_DESCRIPTOR = constants.Types.READOUTSDICT_DESCRIPTOR


class GUIFramework():
    """
    GUI Framework Class Initialization
    A framework for the GUI base and also all GUI elements, so they can both acess the same functions
    Functions include making plots, adding rows to the overview table and building the individual GUI for each element
    GUI Framework is the most fundemental Class in the GUI, it is the backbone of all other GUI related objects.

    Parameters
    ----------  
    GUI_Element : GUIElement
        The GUI Element Object that this GUI Framework belogs to
    time_start : float
        The timestamp at which is to be considered t=0 in the plots
    default_plot_len : int
            The default number of samples that are stored in the plot
    """

    def __init__(self, GUI_Element : GUIElement, time_start : float, default_plot_len : int = 6000):
        
        #Agri new attribute
        self.notification_expires_at = None
        self.report_notification: Callable[[str, str, bool], None] | None = None
        self.notification_queue = deque() #Store pending notifications in the first-in, first-out order

        self.GUI_Element = GUI_Element

        self.time_start = time_start

        # Name of GUI Element (Used for naming conflict aviodance)
        self.name = GUI_Element.name # Used so that tags dont overlap between instances
        
        # Only for GUIBase so it knows which attr from plot drop were from another GUIElement
        self.plot_drop_attr : dict[str, tuple[str, str]] = {} # Format : attribute, name (Of the GUIElement attribute is from)

        # Status related
        self.status = GUI_Element.status
        self.tag_sys_status_button = GUI_Element.tag_sys_status_button

        # Limits on attributes
        self.limits : LimitDataDict = GUI_Element.limits

        # Finding which attributes from the GUI element should be displayed on the simple or non-simple GUI build
        self.main_readouts = GUI_Element.main_readouts
        self.non_main_readouts = GUI_Element.non_main_readouts

        self.readouts : ReadoutsDict = GUI_Element.readouts

        self.setting_readouts = GUI_Element.setting_readouts

        # For tracking what readouts need to be, list contains the string representation of the readout name 
        self.alert_readouts : AlertDict = {readout : False for readout in GUI_Element.readouts.keys()}

        # Multi call related
        self.add_plot_times_called = 0

        self.build_individual_times_called = -1
        self.build_individual_tracker : dict[int, bool] = {}

        # Tag Related
        self.tag_plot_tab_bar : str = self.name + "_Plot_Tab_Bar" # Tab bar to add plots to
        
        self.tag_readouts : TagDict = dict({})

        self.tag_plot_tabs : TagDict = dict({})
        self.tag_plot_settings_groups : TagDict = dict({})
        self.tag_plot_child_windows : TagDict = dict({})
        self.tag_plots : TagDict = dict({})
        self.tag_plot_series : TagDict = dict({})
        self.tag_plot_num_samples : TagDict = dict({})
        self.tag_plot_X_lim : TagDict = dict({})
        self.tag_plot_Y_lim : TagDict = dict({})

        self.tag_overview_table_readout : TagDict = dict({})
        self.tag_overview_table_checkbox : TagDict = dict({})
        self.tag_overview_table_upper_limit : TagDict = dict({})
        self.tag_overview_table_lower_limit : TagDict = dict({})

        self.plot_data : PlotDataDict = GUI_Element.plot_data
        self.plot_fit_offset_factor : float = 0.1 # The factor of extra space from fitting the max and min of the plot so the plot has some space above/below the max and min values
        
        self.autofit_Y_axis : bool = True # Autofit plots Y flag
        self.autofit_X_axis : bool = True # Autofit plots X flag
        self.range_fit : bool = True # Fits the range of data zoomed in on instead of the total plot

        self.plot_settings_height : int = 70

        self.default_plot_len = default_plot_len 

        # Needed for the images on the settings tab to know if this framework updates the LJ or the COM port one
        if hasattr(self.GUI_Element, "COM_port") or self.name == 'SerialCommander':
            self.image_type = 'COM'
        else:
            self.image_type = 'LJ'
    #---------------------------------------------------------------------------------------------------
    #   Functions
    #---------------------------------------------------------------------------------------------------

    #-------------------------------------- Resize Callback -----------------------------------------------
    def callback_resize(self, width, height) -> None:
        """
        The callback called when the window is resized

        Makes sure that things are still in the correct positions when a resize is done
        """

        #for key in self.tag_plot_child_windows.keys():
        #    if 'individual' in self.tag_plot_child_windows[key]:
        #        calculated_height = height - (3*GUI_constants.SIZE_TAB + 4*GUI_constants.SIZE_BORDER + GUI_constants.SIZE_MENU_BAR + self.plot_settings_height + self.individual_tab_plot_label_y_offset)
        #    else:
        #        calculated_height = height - (2*GUI_constants.SIZE_TAB + 3*GUI_constants.SIZE_BORDER + GUI_constants.SIZE_MENU_BAR + self.plot_settings_height) -500
        #    
        #    dpg.configure_item(self.tag_plot_child_windows[key], height=calculated_height)        

    #-------------------------------------- GUI Building Functions -----------------------------------------------

    def build_overview_table(self, parent : str | int):
        """
        Builds the GUI Elements full overview table
        """
        
        for attribute, (label, description, unit_label, unit, readout_type, readout_config) in self.readouts.items():
            #print(attribute, (label, unit))
            self.add_overview_row(parent, attribute, label, unit, self.limits[attribute][1], self.limits[attribute][0])
        

    def add_overview_row(self, parent : str | int, attribute : str, label : str, unit : str, limits : tuple[float, float] | None, limit_enable : bool, button_width : int = 100, limit_width : int = 100, spacer_height : int = 8):
        """
        Builds an individual row in the measurement overview table
        """

        # Readout value tag dict
        self.tag_overview_table_readout.update({attribute : self.name + "_Table_Value_Button_" + label})
        this_tag_overview_table_readout = self.tag_overview_table_readout[attribute]

        # Checkbox limit enable tag dict
        self.tag_overview_table_checkbox.update({attribute : self.name + "_Table_Limit_Checkbox_" + label})
        this_tag_overview_table_checkbox = self.tag_overview_table_checkbox[attribute]

        # Upper limit tag dict
        self.tag_overview_table_upper_limit.update({attribute : self.name + "_Table_Limit_Upper_" + label})
        this_tag_overview_table_upper_limit = self.tag_overview_table_upper_limit[attribute]
        
        # Lower limit tag dict
        self.tag_overview_table_lower_limit.update({attribute : self.name + "_Table_Limit_Lower_" + label})
        this_tag_overview_table_lower_limit = self.tag_overview_table_lower_limit[attribute]

        if isinstance(limits, type(None)):
            default_upper_limit = 0
            default_lower_limit = 0
        else:
            default_upper_limit = limits[1]
            default_lower_limit = limits[0]   
        
        filter_key = self.name + ' ' + label + ' ' + unit

        with dpg.table_row(parent=parent, filter_key=filter_key):

            # Measurement Label
            with dpg.table_cell():
                dpg.add_spacer(height=spacer_height)
                measurement_label = dpg.add_button(label=self.name + ' ' + label + ' ' + unit)

                with dpg.tooltip(measurement_label):
                    dpg.add_text("Click and Drag me to a plot to add me to the plot!\n" + self.readouts[attribute][READOUTSDICT_HOVER])

                with dpg.drag_payload(parent=measurement_label, drag_data=(self.GUI_Element.name, attribute), payload_type=GUI_constants.PAYLOAD_PLOT_DRAG):
                    dpg.add_text("Drag to a plot to add " + label + " to it")
                
                dpg.bind_item_theme(measurement_label, GUI_constants.THEME_BTN_TRANSPARENT)
                
            # Measurement Readout
            with dpg.table_cell():
                dpg.add_spacer(height=spacer_height)
                # If Analog or digital readout
                if self.readouts[attribute][READOUTSDICT_TYPE] == 'Analog':
                    dpg.add_button(label=self.readouts[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute), width=button_width, tag=this_tag_overview_table_readout, enabled=False)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_BTN_READOUT)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Digital':
                    dpg.add_button(label=self.text_conversion(getattr(self.GUI_Element, attribute), self.readouts[attribute][READOUTSDICT_CONFIG][0]), width=button_width, tag=this_tag_overview_table_readout, enabled=False)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_BTN_READOUT)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Float':
                    dpg.add_drag_float(default_value=getattr(self.GUI_Element, attribute), format=self.readouts[attribute][READOUTSDICT_CONFIG][0], min_value=self.readouts[attribute][READOUTSDICT_CONFIG][1], max_value=self.readouts[attribute][READOUTSDICT_CONFIG][2], speed=self.readouts[attribute][READOUTSDICT_CONFIG][3], width=button_width, callback=self._set_value_callback, user_data=attribute, tag=this_tag_overview_table_readout) 
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_DRAG)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Int':
                    dpg.add_drag_int(default_value=getattr(self.GUI_Element, attribute), width=button_width, min_value=self.readouts[attribute][READOUTSDICT_CONFIG][0], max_value=self.readouts[attribute][READOUTSDICT_CONFIG][1], speed=self.readouts[attribute][READOUTSDICT_CONFIG][2], callback=self._set_value_callback, user_data=attribute, tag=this_tag_overview_table_readout) 
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_DRAG)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Button':
                    dpg.add_button(label=self.text_conversion(getattr(self.GUI_Element, attribute), self.readouts[attribute][READOUTSDICT_CONFIG][0]), width=button_width, callback=self._button_callback, user_data=attribute, tag=this_tag_overview_table_readout, enabled=True) 
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_BTN_ENABLED)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Combo':
                    dpg.add_combo(self.readouts[attribute][READOUTSDICT_CONFIG][0], default_value=self.readouts[attribute][READOUTSDICT_CONFIG][1], width=button_width, tag=this_tag_overview_table_readout, callback=self._set_value_callback, user_data=attribute)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_TEXT)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Text':
                    dpg.add_input_text(default_value=getattr(self.GUI_Element, attribute), hint=self.readouts[attribute][READOUTSDICT_CONFIG][0], width=button_width, tag=this_tag_overview_table_readout, callback=self._set_value_callback, user_data=attribute, on_enter=True)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_TEXT)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Int':
                    dpg.add_input_int(default_value=getattr(self.GUI_Element, attribute), width=button_width, tag=this_tag_overview_table_readout, callback=self._set_value_callback, user_data=attribute, on_enter=True)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_TEXT)

                elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Float':
                    dpg.add_input_float(default_value=getattr(self.GUI_Element, attribute), format=self.readouts[attribute][READOUTSDICT_CONFIG][0], width=button_width, tag=this_tag_overview_table_readout, callback=self._set_value_callback, user_data=attribute, on_enter=True)
                    dpg.bind_item_theme(this_tag_overview_table_readout, GUI_constants.THEME_TEXT)
                    
                else:
                    print('ERROR: Could not find specified type of readout: ', self.readouts[attribute][READOUTSDICT_TYPE])
                    self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'ERROR: Could not find specified type of readout: ', self.readouts[attribute][READOUTSDICT_TYPE])

                    raise Exception

                #dpg.add_button(label=str(getattr(self.GUI_Element, attribute)), tag=this_tag_overview_table_readout, width=button_width)
                dpg.bind_item_font(this_tag_overview_table_readout, GUI_constants.FONT_SMALL)
                
            # Limit Inputs
            # Only valid to have limits for non binary values
            if self.readouts[attribute][READOUTSDICT_TYPE] == 'Analog' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Float' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Int':
                    
                with dpg.table_cell():
                    dpg.add_drag_float(default_value=default_upper_limit, format='%.1f', width=limit_width, tag=this_tag_overview_table_upper_limit, callback=self.callback_upper_limit, user_data=attribute)
                    dpg.add_drag_float(default_value=default_lower_limit, format='%.1f', width=limit_width, tag=this_tag_overview_table_lower_limit, callback=self.callback_lower_limit, user_data=attribute)
                    
                    dpg.bind_item_theme(this_tag_overview_table_upper_limit, GUI_constants.THEME_DRAG)
                    dpg.bind_item_theme(this_tag_overview_table_lower_limit, GUI_constants.THEME_DRAG)
                    dpg.bind_item_font(this_tag_overview_table_upper_limit, GUI_constants.FONT_SMALL)
                    dpg.bind_item_font(this_tag_overview_table_lower_limit, GUI_constants.FONT_SMALL)

                # Checkbox
                with dpg.table_cell():
                    dpg.add_spacer(height=spacer_height)
                    with dpg.group(horizontal=True):
                        dpg.add_text('')
                        dpg.add_checkbox(default_value=limit_enable, tag=this_tag_overview_table_checkbox, user_data=attribute, callback=self._limit_enable_callback)
                        dpg.bind_item_theme(this_tag_overview_table_checkbox, GUI_constants.THEME_BORDER)    
            else:
                with dpg.table_cell():
                    dpg.add_spacer(height=45)
                with dpg.table_cell():
                    pass

    def _limit_enable_callback(self, sender : str | int, app_data : bool, user_data : str):
        """
        Changes whether the limits for a given readout are enabled or disabled
        app_data is whether the checkbox is checked or not
        user_data is the attribute to change the limit for
        """

        attr = user_data

        # Update the limit
        #print('For ', attr, ' app_data from checkbox: ', app_data)
        #print('alert readouts ', self.alert_readouts)
        #print('limits ', self.limits)
        
        self.limits[attr] = (app_data, self.limits[attr][1])
        
        if not app_data:
            # Update the theme of the limit to disabled if turning it off
            if self.readouts[attr][READOUTSDICT_TYPE] == 'Analog' or self.readouts[attr][READOUTSDICT_TYPE] == 'Digital':
                default_theme = GUI_constants.THEME_BTN_READOUT
            elif self.readouts[attr][READOUTSDICT_TYPE] == 'Button':
                default_theme = GUI_constants.THEME_BTN_ENABLED
            elif self.readouts[attr][READOUTSDICT_TYPE] == 'Drag Float' or self.readouts[attr][READOUTSDICT_TYPE] == 'Drag Int':
                default_theme = GUI_constants.THEME_DRAG
            else:
                print('ERROR: Could not find specified type of readout: ', self.readouts[attr][READOUTSDICT_TYPE])
                self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'ERROR: Could not find specified type of readout: ', self.readouts[attr][READOUTSDICT_TYPE])

                raise Exception
            
            dpg.bind_item_theme(self.tag_overview_table_readout[attr], default_theme)

            for times_instantiated in range(self.build_individual_times_called + 1):
                 # Checks if not simple (Means that all attr were defined) or check that the attribute is in the main readout list so it is defined when simple
                if not self.build_individual_tracker[times_instantiated] or attr in self.main_readouts:
                    #print('readouts ', self.tag_readouts)
                    dpg.bind_item_theme(self.tag_readouts[attr + str(times_instantiated)], default_theme)
                
            # Remove from the alerts as well
            if attr in self.alert_readouts:
                self.alert_readouts[attr] = False
    
    def build_individual_readouts(self, 
            parent : int | str = dpg.last_container(),
            simple : bool = False,
            settings : bool = False,
            pos : tuple[int, int] = (0, 0),
            width : int = -1,
            height : int = -1,
            text_x_pos : int = 15,
            header_text_x_pos : int = 10,
            button_width : int = 100,
            button_height : int = 40,
            auto_resize_y = False
            # Add more here later
            ) -> None:
        """
        This is where the individual GUI element readouts are built
        
        """

        border = False

        if not settings:
            self.build_individual_times_called += 1
            self.build_individual_tracker.update({self.build_individual_times_called: simple})

        
        if settings: # If simple then only display the settings, only called once
            iter_list = self.setting_readouts.keys()
            readout_dict = self.setting_readouts
            text = self.GUI_Element.name + ' Settings'
            header_text_x_pos = int((width - len(text) * GUI_constants.FONT_WIDTH_MEDIUM)//2)
            linewidth = width-text_x_pos
            drag_offset = 10
            this_tag_tab_windows = self.name + "Tab_Individual_Settings_Child_Window"

        elif simple: # If simple then only display the main readouts, for the controller tab, only called once
            iter_list = self.main_readouts
            readout_dict = self.readouts
            text = self.GUI_Element.name
            header_text_x_pos = int((width - len(text) * GUI_constants.FONT_WIDTH_MEDIUM)//2)
            linewidth = width-text_x_pos
            drag_offset = 0
            border = True

            # Controller Dict update to enable resize of window on window
            self.tag_controller_tab_window = self.name + "_Controller_Tab_Individual_Readouts_Child_Window"
            this_tag_tab_windows = self.tag_controller_tab_window
        else:
            iter_list = self.non_main_readouts + self.main_readouts
            readout_dict = self.readouts
            text = 'Readouts'
            linewidth = 140
            drag_offset = 10
            this_tag_tab_windows = self.name + "Tab_Individual_Readouts_Child_Window" + str(self.build_individual_times_called)
            

        with dpg.child_window(parent=parent, pos=pos, width=width, height=height, auto_resize_y=auto_resize_y, tag=this_tag_tab_windows, border=border):
            
            y_pos = 10
            y_step = 10 + button_height

            if width == -1:
                value_x_pos = 190
            else:
                value_x_pos = width - text_x_pos - button_width


            title_text = dpg.add_text(text, pos=[header_text_x_pos, y_pos])
            dpg.bind_item_font(title_text, GUI_constants.FONT_MEDIUM)
            y_pos += 30

            with dpg.group(pos=[0, y_pos]):
                with dpg.drawlist(width=linewidth + 2*text_x_pos, height=2):
                    dpg.draw_line((text_x_pos, 0), (linewidth, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)
            y_pos += 10
            
            with dpg.group(pos=[0, y_pos]):
                for attribute in iter_list:
                    
                    # If settings then will only be called once so dont need to worry about keeping tracked of build_individual_times_called
                    if settings:
                        self.tag_readouts.update({attribute : self.name + attribute})
                        this_tag_readouts = self.tag_readouts[attribute]
                    else:
                        self.tag_readouts.update({attribute + str(self.build_individual_times_called): self.name + attribute + str(self.build_individual_times_called)})
                        this_tag_readouts = self.tag_readouts[attribute + str(self.build_individual_times_called)]

                    #if self.name == 'Recorder':
                    #print('Tag is this: ', this_tag_readouts)
                    #print(self.name, ':', self.tag_readouts)

                    text = dpg.add_button(label=readout_dict[attribute][0] + ' ' + readout_dict[attribute][3], pos=[text_x_pos, y_pos], height=button_height)
                    dpg.bind_item_theme(text, GUI_constants.THEME_BTN_TRANSPARENT)

                    if not simple or settings:
                        with dpg.drag_payload(parent=text, drag_data=(self.GUI_Element.name, attribute), payload_type=GUI_constants.PAYLOAD_PLOT_DRAG):
                            dpg.add_text("Drag to a plot to add " + readout_dict[attribute][0] + " to it")

                    if not simple:
                        with dpg.tooltip(text):
                            if settings:
                                dpg.add_text(self.setting_readouts[attribute][READOUTSDICT_HOVER])
                            else:
                                dpg.add_text(self.readouts[attribute][READOUTSDICT_HOVER]) 

                    # If Analog or digital readout
                    if readout_dict[attribute][READOUTSDICT_TYPE] == 'Analog':
                        dpg.add_button(label=readout_dict[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute), width=button_width, height=button_height, tag=this_tag_readouts, enabled=False, pos=[value_x_pos, y_pos])
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_BTN_READOUT)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Digital':
                        dpg.add_button(label=self.text_conversion(getattr(self.GUI_Element, attribute), readout_dict[attribute][READOUTSDICT_CONFIG][0]), width=button_width, height=button_height, tag=this_tag_readouts, enabled=False, pos=[value_x_pos, y_pos])
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_BTN_READOUT)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Drag Float':
                        dpg.add_drag_float(default_value=getattr(self.GUI_Element, attribute), format=readout_dict[attribute][READOUTSDICT_CONFIG][0], min_value=readout_dict[attribute][READOUTSDICT_CONFIG][1], max_value=readout_dict[attribute][READOUTSDICT_CONFIG][2], speed=readout_dict[attribute][READOUTSDICT_CONFIG][3], width=button_width, tag=this_tag_readouts, pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_DRAG)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Drag Int':
                        dpg.add_drag_int(default_value=getattr(self.GUI_Element, attribute), width=button_width, tag=this_tag_readouts, min_value=readout_dict[attribute][READOUTSDICT_CONFIG][0], max_value=readout_dict[attribute][READOUTSDICT_CONFIG][1], speed=readout_dict[attribute][READOUTSDICT_CONFIG][2], pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_DRAG)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Button':
                        dpg.add_button(label=self.text_conversion(getattr(self.GUI_Element, attribute), readout_dict[attribute][READOUTSDICT_CONFIG][0]), width=button_width, height=button_height, tag=this_tag_readouts, pos=[value_x_pos, y_pos], callback=self._button_callback, user_data=attribute)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_BTN_ENABLED)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Combo':
                        dpg.add_combo(readout_dict[attribute][READOUTSDICT_CONFIG][0], default_value=readout_dict[attribute][READOUTSDICT_CONFIG][1], width=button_width, tag=this_tag_readouts, pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_TEXT)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Input Text':
                        dpg.add_input_text(default_value=getattr(self.GUI_Element, attribute), hint=readout_dict[attribute][READOUTSDICT_CONFIG][0], width=button_width, tag=this_tag_readouts, pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute, on_enter=True)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_TEXT)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Input Int':
                        dpg.add_input_int(default_value=getattr(self.GUI_Element, attribute), width=button_width, tag=this_tag_readouts, pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute, on_enter=True)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_TEXT)

                    elif readout_dict[attribute][READOUTSDICT_TYPE] == 'Input Float':
                        dpg.add_input_float(default_value=getattr(self.GUI_Element, attribute), format=readout_dict[attribute][READOUTSDICT_CONFIG][0], width=button_width, tag=this_tag_readouts, pos=[value_x_pos, y_pos+drag_offset], callback=self._set_value_callback, user_data=attribute, on_enter=True)
                        dpg.bind_item_theme(this_tag_readouts, GUI_constants.THEME_TEXT)

                    else:
                        print('ERROR: Could not find specified type of readout: ', readout_dict[attribute][READOUTSDICT_TYPE])
                        self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'ERROR: Could not find specified type of readout: ', readout_dict[attribute][READOUTSDICT_TYPE])

                        raise Exception
                    
                    y_pos += y_step

    def build_connections_image_tab_settings(self, parent : str | int, img : str, img_size : tuple[int, int], image_pos_dict : dict, pos : tuple[int, int] = (0, 0)):
        """
        Builds the connections images in settings tabs
        """
        
        x_pos = 10
        y_pos = 10

        # Image position building LabJack
        self.tag_tab_settings_img = self.name + "_Tab_Settings_Image"

        self.tag_text_connections_diagram : dict[str, str] = dict({})

        self.image_aspect_ratio_w_h = img_size[0]/img_size[1]

        self.tag_tab_settings_img_child_window = self.name + "_Tab_Settings_Image_Child_Window"

        self.y_image_offset = 40
        self.x_image_offset = 40

        with dpg.child_window(parent=parent, pos=pos, always_auto_resize=True, border=False, no_scrollbar=True, no_scroll_with_mouse=True):
            
            with dpg.child_window(no_scrollbar=True, no_scroll_with_mouse=True, always_auto_resize=True, tag=self.tag_tab_settings_img_child_window):
                
                dpg.add_image(img, pos=[self.x_image_offset, self.y_image_offset], height=img_size[0], width=img_size[1], tag=self.tag_tab_settings_img)
                if self.image_type == 'LJ':
                    image_pos_LJ_lookup : dict[str, tuple[int, int]] = image_pos_dict
                    for key, value in image_pos_LJ_lookup.items():
                        # connections LJ tag dict
                        self.tag_text_connections_diagram.update({key : self.name + key + "_Text_Connections_Diagram"})
                        this_tag_text_connections_diagram = self.tag_text_connections_diagram[key]
                        dpg.add_text('', pos=value, tag=this_tag_text_connections_diagram)
                else:
                    image_pos_COM_lookup : dict[str, tuple[tuple[int, int], tuple[int, int]]] = image_pos_dict
                    for key, value in image_pos_COM_lookup.items():
                        # connections COM tag dict
                        self.tag_text_connections_diagram.update({'COM_text' + str(key) : self.name + 'COM_text' +  str(key) + "_Text_Connections_Diagram"})
                        this_COM_tag_text_connections_diagram = self.tag_text_connections_diagram['COM_text' + str(key)]

                        self.tag_text_connections_diagram.update({'element_label' + str(key) : self.name + 'element_label' + str(key) + "_Text_Connections_Diagram"})
                        this_label_tag_text_connections_diagram = self.tag_text_connections_diagram['element_label' + str(key)]

                        dpg.add_text('', pos=value[0], tag=this_COM_tag_text_connections_diagram)
                        dpg.add_text('', pos=value[1], tag=this_label_tag_text_connections_diagram)

            
            title_text = dpg.add_text('Current Connections', pos=[x_pos, y_pos])
            dpg.bind_item_font(title_text, GUI_constants.FONT_MEDIUM)
            y_pos += 30
            with dpg.group(pos=[0, y_pos]):
                with dpg.drawlist(width=190, height=2):
                    dpg.draw_line((x_pos, 0), (180, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)

    def _set_value_callback(self, sender : str | int, app_data : Any, user_data : str):
        """
        Updates the values on callback from the GUI
        app_data is the new value to set to the attribute
        user_data is the attribute
        """
        setattr(self.GUI_Element, user_data, app_data)
    
        #self.GUI_Element.printer('Attribute Set to: ', getattr(self, user_data, app_data), 'Tried to set to: ', user_data, app_data)

    def _button_callback(self, sender : str | int, app_data : Any, user_data : str):
        """
        Updates the values on callback from the GUI
        
        user_data is the attribute
        """
        old_value = getattr(self.GUI_Element, user_data)
        
        value_type = type(old_value)

        if isinstance(value_type, bool):
            high_set = True
            low_set = False
        else:
            high_set = 1
            low_set = 0

        if old_value == high_set:
            setattr(self.GUI_Element, user_data, low_set)
            self.GUI_Element.write()
        elif old_value == low_set:
            setattr(self.GUI_Element, user_data, high_set)
            self.GUI_Element.write()
        else:
            print("Invalid Value set on button callback of: ", old_value)
            self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, "Invalid Value set on button callback of: ", old_value)

        # Needs to check if the button is from the settings or the readouts tab, does this by trying to find the value in readouts and if it does not exists assumes its from settings
        readout_properties : tuple | None = self.GUI_Element.readouts.get(user_data)

        if isinstance(readout_properties, type(None)):
            button_label : str = self.GUI_Element.setting_readouts[user_data][READOUTSDICT_CONFIG][0]
            # If crashes here its because something is wrong with setting_readouts or the readout does not exist within setting_readouts
        else:
            button_label : str = readout_properties[READOUTSDICT_CONFIG][0]

        dpg.configure_item(sender, label=self.text_conversion(getattr(self.GUI_Element, user_data), button_label))

        #self.PWM_update() # When changed then do something

        #self.printer('Attribute Set to: ', getattr(self, attribute, data))

    def text_conversion(self, value : bool | int, format : str | None = None):
        """
        Converts a True/False or 1/0 into a text representation such as On/Off or Enabled/Disabled etc...
        format specifies what the 2 options are format='On/Off' means 1=On, 0=Off
        """

        if isinstance(format, type(None)):
            return str(value)
        else:
            if value or value == 1:
                return format.split("/")[0]
            elif not value or value == 0:
                return format.split("/")[1]

    def build_status(self, parent : int | str, pos : tuple[int, int], text_x_pos : int = 15, value_x_pos : int = 195, button_width : int = 75, button_height : int = 25):
        """
        This is the status window in the left side of the GUI saying the status of everything initialized
        This is a template for what that status should involve
        """

        with dpg.group(parent=parent, pos=pos):
            dpg.add_text(self.name + ' State', pos=[text_x_pos, pos[1]])
            if self.status:
                text = "Connected"
                colour = GUI_constants.THEME_BTN_READOUT_GREEN
            else:
                text = "Disconnected"
                colour = GUI_constants.THEME_BTN_READOUT_RED

            dpg.add_button(label=text, pos=[value_x_pos, pos[1]], width=button_width, height=button_height, tag=self.tag_sys_status_button, enabled=False)
            dpg.bind_item_theme(self.tag_sys_status_button, colour)

    def update_readout_theme(self) -> None:
        """
        Changes the color of things if the value is approaching the limits and adds them to the alerts area
        """
        
        for attr, limits in self.limits.items():
            if limits[0] and not isinstance(limits[1], type(None)):
                upper_limit = limits[1][1]
                lower_limit = limits[1][0]

                if self.readouts[attr][READOUTSDICT_TYPE] == 'Analog' or self.readouts[attr][READOUTSDICT_TYPE] == 'Digital':
                    red_theme = GUI_constants.THEME_BTN_READOUT_RED
                    yellow_theme = GUI_constants.THEME_BTN_READOUT_YELLOW
                    default_theme = GUI_constants.THEME_BTN_READOUT
                elif self.readouts[attr][READOUTSDICT_TYPE] == 'Button':
                    red_theme = GUI_constants.THEME_BTN_ENABLED_RED
                    yellow_theme = GUI_constants.THEME_BTN_ENABLED_YELLOW
                    default_theme = GUI_constants.THEME_BTN_ENABLED
                elif self.readouts[attr][READOUTSDICT_TYPE] == 'Drag Float' or self.readouts[attr][READOUTSDICT_TYPE] == 'Drag Int':
                    red_theme = GUI_constants.THEME_DRAG_RED
                    yellow_theme = GUI_constants.THEME_DRAG_YELLOW
                    default_theme = GUI_constants.THEME_DRAG
                else:
                    print('ERROR: Could not find specified type of readout: ', self.readouts[attr][READOUTSDICT_TYPE])
                    self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'ERROR: Could not find specified type of readout: ', self.readouts[attr][READOUTSDICT_TYPE])

                    raise Exception
                
                if getattr(self.GUI_Element, attr) > (upper_limit * GUI_constants.LIMIT_RED_MAX) or getattr(self.GUI_Element, attr) < (lower_limit * (1 + GUI_constants.LIMIT_RED_MIN)):
                    theme_to_bind = red_theme
                    self.alert_readouts[attr] = True
                elif getattr(self.GUI_Element, attr) > (upper_limit * GUI_constants.LIMIT_YELLOW_MAX) or getattr(self.GUI_Element, attr) < (lower_limit * (1 + GUI_constants.LIMIT_YELLOW_MIN)):
                    theme_to_bind = yellow_theme
                    self.alert_readouts[attr] = False
                else:
                    theme_to_bind = default_theme
                    self.alert_readouts[attr] = False
                
                # Bind theme to Overview tab readouts
                dpg.bind_item_theme(self.tag_overview_table_readout[attr], theme_to_bind)

                # Bind theme to individual tabs
                for times_instantiated in range(self.build_individual_times_called + 1):
                    
                    # Checks if not simple (Means that all attr were defined) or check that the attribute is in the main readout list so it is defined when simple
                    if not self.build_individual_tracker[times_instantiated] or attr in self.main_readouts:
                        
                        dpg.bind_item_theme(self.tag_readouts[attr + str(times_instantiated)], theme_to_bind)

    
    #-------------------------------------- Plot Related Functions -----------------------------------------------

    def build_plot_tab_individual(self, parent : str | int, pos : tuple[int, int] = (0, 0), individual=True):
        """
        Builds the plot tab GUI for the individual windows
        """

        plot_height = 600

        y_pos = 10
        x_pos = 10

        with dpg.child_window(parent=parent, pos=pos, autosize_x=True, autosize_y=True, border=False): #always_auto_resize=True 
            title_text = dpg.add_text('Measurement Plots', pos=[x_pos, y_pos])
            dpg.bind_item_font(title_text, GUI_constants.FONT_MEDIUM)
            y_pos += 30
            with dpg.group(pos=[0, y_pos]):
                with dpg.drawlist(width=190, height=2):
                    dpg.draw_line((x_pos, 0), (180, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)
            y_pos += 10

            self.individual_tab_plot_label_y_offset = y_pos

            with dpg.group(pos=[x_pos, y_pos]):
                with dpg.tab_bar(reorderable=True, tag=self.tag_plot_tab_bar):
                    for plot_label, series_dicts in self.plot_data.items():
                        self.add_plot(plot_label, series_dicts, parent=self.tag_plot_tab_bar, individual=individual)
                        
                    with dpg.item_handler_registry() as add_plot_handler:
                        dpg.add_item_clicked_handler(button=dpg.mvMouseButton_Left, user_data=True, callback=self.callback_add_plot)
                        dpg.add_item_clicked_handler(button=dpg.mvMouseButton_Right)

                    with dpg.tab(label=' + ') as add_plot_tab:
                        dpg.bind_item_handler_registry(add_plot_tab, add_plot_handler)

    def _plot_drop(self, sender : str | int, app_data : str, user_data : Any):
        """
        The callback for adding the drag and dropped thing to the plot it was dragged into

        app_data is the (self.GUI_Element.name, attribute) to add to the plot
        """
        #print(dpg.get_item_info(sender))
        #yaxis1 = dpg.get_item_info(sender)["children"][1][0]
        
        plot_axes = dpg.get_item_info(sender)["children"]
        plot_label = dpg.get_item_alias(sender).split("_")[-1]

        #print("Data Recieved from app_data for _plot_drop: ", app_data)

        attribute = app_data[1]
        name = app_data[0]

        self.GUI_Element.printer(app_data)

        if name != self.GUI_Element.name:
            # Then we know its on the overview tab, 
            # since only that is where plot drop can go to a different GUI Element

            GUI_Element : GUIElement = self.GUI_Element._get_GUI_element(name) # Only defined for GUIBase

            readouts = GUI_Element.readouts

            self.plot_drop_attr.update({name + attribute : (name, attribute)})

            plot_series_label = name +  ' ' + readouts[attribute][READOUTSDICT_DESCRIPTOR] # Want to include the name of the GUIElement since some have the same readout names, such as the 2 CO2 meters both having CO2 as a readout

            attribute_label = name+attribute

        else:
            GUI_Element = self.GUI_Element

            readouts = self.readouts

            plot_series_label = readouts[attribute][0]

            attribute_label = attribute

        if readouts[attribute][READOUTSDICT_TYPE] == 'Combo' or readouts[attribute][READOUTSDICT_TYPE] == 'Input Text':
            self.GUI_Element.printer("Cannot add", readouts[attribute][0], "onto to the Plot: " + plot_label + " because it is a text input and has no numerical value")
            self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, "Cannot add", readouts[attribute][0], "onto to the Plot: " + plot_label + " because it is a text input and has no numerical value")
            self.popup_message("Cannot add " + readouts[attribute][0] + "onto to the Plot: " + plot_label + " because it is a text input and has no numerical value", "Plot Series Datatype Error:")

        else:
            #print(dpg.get_item_info(plot_axes[1][0])) #-> 0 is the X Axis
            #print(dpg.get_item_info(plot_axes[1][1])) #-> 1 is the Y Axis
            #print(dpg.get_item_label(plot_axes[1][2])) #-> 2 is y axis 2 etc..
            

            error = False
            same_axis = False

            #print('[' + dpg.get_item_label(plot_axes[1][1]).split("[")[-1] == readouts[attribute][READOUTSDICT_UNIT])

            if len(plot_axes[1]) <= 1:
                axis_num = dpg.mvYAxis
                #print('Axis 1', axis_num) # type: ignore
            elif '[' + dpg.get_item_label(plot_axes[1][1]).split("[")[-1] == readouts[attribute][READOUTSDICT_UNIT]: # type: ignore -> If the unit is the same
                yaxis = plot_axes[1][1]
                same_axis = True
            elif len(plot_axes[1]) == 3 and '[' + dpg.get_item_label(plot_axes[1][2]).split("[")[-1]  == readouts[attribute][READOUTSDICT_UNIT]: # type: ignore -> If the unit is the same
                yaxis = plot_axes[1][2]
                same_axis = True
            elif len(plot_axes[1]) == 4 and '[' + dpg.get_item_label(plot_axes[1][3]).split("[")[-1] == readouts[attribute][READOUTSDICT_UNIT]: # type: ignore -> If the unit is the same
                yaxis = plot_axes[1][3]
                same_axis = True
            else:
                if len(plot_axes[1]) == 2:
                    if dpg.get_item_user_data(plot_axes[1][1]) == dpg.mvYAxis:
                        axis_num = dpg.mvYAxis2
                    else:
                        axis_num = dpg.mvYAxis
                    
                    #print('Axis 1 or 2', axis_num) # type: ignore

                elif len(plot_axes[1]) == 3:
                    list_axes = [dpg.mvYAxis, dpg.mvYAxis2, dpg.mvYAxis3]

                    list_axes.remove(dpg.get_item_user_data(plot_axes[1][1])) # type: ignore -> Will always be an int
                    list_axes.remove(dpg.get_item_user_data(plot_axes[1][2])) # type: ignore -> Will always be an int
                    axis_num = list_axes[0]

                    #print('Axis 1 or 2 or 3', axis_num) # type: ignore

                else:
                    self.GUI_Element.printer('No room left on Plot: ' + plot_label + ' for additional Axis: ' + readouts[attribute][READOUTSDICT_UNIT] + ' from adding Series: ' + plot_series_label + ' Limit: (Max 3 Y-axes)')
                    self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'No room left on Plot: ' + plot_label + ' for additional Axis: ' + readouts[attribute][READOUTSDICT_UNIT] + ' from adding Series: ' + plot_series_label + ' Limit: (Max 3 Y-axes)')
                    self.popup_message('No room left on Plot: ' + plot_label + ' for additional Axis: ' + readouts[attribute][READOUTSDICT_UNIT] + ' from adding Series: ' + plot_series_label + ' Limit: (Max 3 Y-axes)', "Axis Add Error:")
                    error = True

            if not error:
                if not same_axis:
                    yaxis = dpg.add_plot_axis(axis_num, label=readouts[attribute][READOUTSDICT_UNIT_DESCRIPTOR] + ' ' + readouts[attribute][READOUTSDICT_UNIT], parent=sender, user_data=axis_num, auto_fit=self.autofit_Y_axis, range_fit=self.range_fit) # type: ignore -> Not possible to get here without axis_num defined
                    dpg.add_button(parent=self.tag_plot_settings_groups[plot_label], label="Delete Axis: " + readouts[attribute][READOUTSDICT_UNIT_DESCRIPTOR] , user_data=(yaxis, plot_label), callback=self._delete_axis)
                    # MAY BREAK MAY HAVE TO CHECK THE PLOT NAME, THIS ASSUMES ONLY 1 SERIES CAN BE ADDED AT A TIME!

                # Check this is not already on the plot
                if plot_series_label not in self.plot_data[plot_label].keys():

                    this_tag_plot_series = self.name + "_Plot_Series_" + plot_label + plot_series_label
                    self.tag_plot_series.update({plot_label + plot_series_label : this_tag_plot_series})

                    dpg.add_line_series([], [], label=plot_series_label, parent=yaxis, tag=this_tag_plot_series)  # type: ignore
                    dpg.add_button(label="Delete Series", user_data=(plot_label, plot_series_label), parent=dpg.last_item(), callback=self._delete_series)

                    # For every list in the plot_data dict add the corresponding information
                    current_num_samples = dpg.get_value(self.tag_plot_num_samples[plot_label])

                    self.plot_data[plot_label].update({plot_series_label : (attribute_label, readouts[attribute][READOUTSDICT_UNIT_DESCRIPTOR], readouts[attribute][READOUTSDICT_UNIT], deque([], current_num_samples), deque([], current_num_samples))})
                    # Need to do this ^^^ so that the GUI update function knows this new plot exists and to update it

                else:
                    self.GUI_Element.printer('The Series: ' + plot_series_label + ' attempting to be added to the Plot: ' + plot_label + ' is already on the plot')
                    self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, 'The Series: ' + plot_series_label + ' attempting to be added to the Plot: ' + plot_label + ' is already on the plot')
                    self.popup_message('The Series: ' + plot_series_label + ' attempting to be added to the Plot: ' + plot_label + ' is already on the plot', "Series Add Error:")

   
    def _delete_series(self, sender : int | str, app_data : Any, user_data : tuple[str, str]) -> None:
        """
        Deletes the series on a plot
        """

        series_name = user_data[1]
        plot_label = user_data[0]

        print(series_name, plot_label)
        
        # Find out which series match the deleted one and remove it
        del self.plot_data[plot_label][series_name]
        # Need to do this ^^^ otherwise the update_GUI function thinks it still exists and updates it
        
        dpg.delete_item(self.tag_plot_series[plot_label + series_name]) # Delete series

    def _delete_axis(self, sender : int | str, app_data : Any, user_data : tuple[int | str, str]) -> None:
        """
        Deletes the axis on a plot
        """

        axis_tag = user_data[0]
        plot_label = user_data[1]

        axis_num = int(dpg.get_item_user_data(axis_tag)) # type: ignore
        axis_label = str(dpg.get_item_label(axis_tag)) # axis label is y_axis_label + ' ' + y_axis_unit

        # Go through each series and figure out which belong to that axis and delete them
        delete_list = []
        for series_name, (attribute, y_axis_label, y_axis_unit, x_data, y_data) in self.plot_data[plot_label].items():
            #print(y_axis_unit, axis_label)
            if y_axis_unit in axis_label: # If the y_axis unit is in the axis label
                delete_list.append(series_name)
                
        for name in delete_list:
            del self.plot_data[plot_label][name]
        # Need to do this ^^^ otherwise the update_GUI function thinks it still exists and updates it

        dpg.delete_item(axis_tag) # Delete Axis
        dpg.delete_item(sender) # Delete Button        

    def rename_item(self, sender : int | str, app_data : tuple[int, int], user_data : Any) -> None:
        """
        Rename callback for an item
        Renames the item after being called

        sender is the item handler
        app_data contains (mouse_button, tag_thing_clicked_on) 0 = left click, 1 = right click
        """

        if sender == 'rename_item_callback': # If from a callback handles the item name and tag differently
            item_name : str = user_data[1]
            item_tag : str = user_data[0]
        else:
            item_name = str(dpg.get_item_label(app_data[1]))
            item_tag = str(dpg.get_item_alias(app_data[1]))

        def rename_object(sender : int | str, app_data : tuple[int, int], user_data : Any):
            """
            When the user presses ok in the popup_entry this is called
            """

            popup_window = user_data[0]
            rename_text_input = user_data[1]

            new_name = str(dpg.get_item_user_data(rename_text_input))

            dpg.configure_item(item_tag, label=' ' + new_name + ' ')

            dpg.delete_item(popup_window)

        def add_text_input() -> str | int:
            """
            Code to add to the popup entry so custom things can be put in the window
            """
            with dpg.group(horizontal=True):
                dpg.add_spacer(width=30)
                dpg.add_text("New Name: ")
                rename_text_input = dpg.add_input_text(callback=lambda s, a, u: dpg.set_item_user_data(s, a), width=200)
                dpg.add_spacer(width=30)
            return rename_text_input

        self.popup_entry("Rename:" + item_name.rstrip(), "Rename" + item_name + "to:", ok_callback=rename_object, code_to_add=add_text_input)


    def rename_item_callback(self, sender : int | str, app_data : Any, user_data : tuple[str, str, int]) -> None:
        """
        Wrapper for rename_item, so it works on callbacks from regular buttons as well
        """

        dpg.delete_item(user_data[2]) # Remove the context window since it was clicked on

        self.rename_item('rename_item_callback', (0, 0), user_data)

    def tab_context_menu(self, sender : int | str, app_data : tuple[int, int], user_data : bool) -> None:
        """
        The context menu for right clicking on a tab

        sender is the item handler
        app_data contains (mouse_button, tag_thing_clicked_on) 0 = left click, 1 = right click
        user_data contains the individual flag to know if this plot is on the main page or on an individual tab
        """

        item_name = str(dpg.get_item_label(app_data[1]))
        item_tag = str(dpg.get_item_alias(app_data[1]))

        with dpg.window(pos=dpg.get_mouse_pos(local=False), autosize=True, show=True, modal=False, no_move=True, popup=True) as tab_context_window:
            dpg.add_text(item_name)
            dpg.add_separator()

            dpg.add_button(label="Rename:" + item_name + 'Plot', callback=self.rename_item_callback, user_data=(item_tag, item_name, tab_context_window))
            dpg.add_button(label="Delete:" + item_name + 'Plot', callback=self._delete_plot_tab, user_data=(item_tag, item_name))
            dpg.add_button(label="Add New Plot", callback=self.callback_add_plot, user_data=user_data)
    
    def _delete_plot_tab(self, sender : int | str, app_data : Any, user_data : tuple[int | str, str]) -> None:
        """
        Deletes the entire plot tab
        """

        tab_tag = user_data[0]
        tab_name = user_data[1]

        del self.plot_data[dpg.get_item_alias(tab_tag).split("_")[-1]] # Delete the entire tabs data (Axis and series included)

        dpg.delete_item(tab_tag) # Delete tab itself
    
    def callback_add_plot(self, sender : int | str, app_data : tuple[int, int], user_data : bool) -> None:
        """
        Add a plot from a callback

        user_data is the individual flag for the add_plot
        """

        #print(user_data)

        self.add_plot_times_called += 1

        label = 'Custom ' + str(self.add_plot_times_called)

        self.plot_data.update({label : {}})

        self.add_plot(label, {}, parent=self.tag_plot_tab_bar, individual=user_data)

        dpg.set_value(self.tag_plot_tab_bar, self.tag_plot_tabs[label]) # Set new tab to go into

    def add_plot(self, label : str, series_dicts : SeriesDataDict, parent=dpg.last_item(), text_x_pos_offset : int = 10, individual : bool = False):
        """
        Adds another plot to the Measurement plot tab

        label is the plot label
        series are the things you wish to plots name
        y_axis_units are the units for the y axis, more than one creates more axes
        unit_map tells which series belong to which y_axis
        
        Example: series = [Temperature, Internal Pressure, External Pressure], y_axis_units=[C, kPa], map = [0, 1, 1] -> Means temp belongs to axis 0 = C and Internal and External Pressure belong to axis 1 = kPa

        """
        # Plots on individual pages need different sizing than ones on the main page
        if individual:
            individual_text = 'individual'
        else:
             individual_text = ''


        # Tabs tag dict
        self.tag_plot_tabs.update({label : self.name + "_Plot_Tab_" + label})
        this_tag_plot_tabs = self.tag_plot_tabs[label]
        
        # Plot Settings tag dict
        self.tag_plot_settings_groups.update({label : self.name + "_Plot_Settings_Group_" + label})
        this_tag_plot_settings_groups = self.tag_plot_settings_groups[label]

        # Plot Child window tag dict
        self.tag_plot_child_windows.update({label : self.name + "_Plot_Child_Window_" + label + individual_text})
        this_tag_plot_child_windows = self.tag_plot_child_windows[label]
        
        # Plot itself tag dict
        self.tag_plots.update({label : self.name + "_Plot_" + label})
        this_tag_plots = self.tag_plots[label]

        self.tag_plot_num_samples.update({label : self.name + "_Plot_Num_Samples" + label})
        this_tag_plot_num_samples = self.tag_plot_num_samples[label]
        
        self.tag_plot_X_lim.update({label : self.name + "_Plot_X_Lim" + label})
        this_tag_plot_X_lim = self.tag_plot_X_lim[label]

        self.tag_plot_Y_lim.update({label : self.name + "_Plot_Y_Lim" + label})
        this_tag_plot_Y_lim = self.tag_plot_Y_lim[label]

        with dpg.item_handler_registry() as rename_handler:
            dpg.add_item_double_clicked_handler(button=dpg.mvMouseButton_Left, callback=self.rename_item)
            dpg.add_item_clicked_handler(button=dpg.mvMouseButton_Right, callback=self.tab_context_menu, user_data=individual)


        with dpg.tab(label=' ' + label + ' ', tag=this_tag_plot_tabs, parent=parent): # type: ignore throws error when label does not exist
            dpg.bind_item_handler_registry(this_tag_plot_tabs, rename_handler)
            
            # Plot Settings window
            with dpg.child_window(autosize_x=True, autosize_y=True): #width=-1, height=-1 self.plot_settings_height
                plot_settings_header = dpg.add_text('Plot Settings', pos=[text_x_pos_offset, 0])
                dpg.bind_item_font(plot_settings_header, GUI_constants.FONT_MEDIUM)
                
                with dpg.group(pos=[0, 30]):
                    with dpg.drawlist(width=190, height=2):
                        dpg.draw_line((text_x_pos_offset, 0), (180, 0), thickness=2, color=GUI_constants.COLOR_DRAW_LINE)
                
                with dpg.group(pos=[0, 40], tag=this_tag_plot_settings_groups, horizontal=True):
                    dpg.add_spacer(width=text_x_pos_offset)
                    dpg.add_drag_int(label="Number of Samples", default_value=self.default_plot_len, speed=100, min_value=1, max_value=10000, width=100, user_data=label, callback=self.callback_num_samples, tag=this_tag_plot_num_samples)
                    dpg.add_checkbox(label="Autofit X Axis", default_value=self.autofit_X_axis, tag=this_tag_plot_X_lim, callback=self.callback_autofit_x_axis, user_data=this_tag_plots)
                    dpg.add_checkbox(label="Autofit Y Axes", default_value=self.autofit_Y_axis, tag=this_tag_plot_Y_lim, callback=self.callback_autofit_y_axis, user_data=this_tag_plots)

                # Actual plot
                #with dpg.child_window(width=-1, height=-1): #height=60 height=dpg.get_viewport_client_height() - (3*GUI_constants.SIZE_TAB + 3*GUI_constants.SIZE_BORDER + GUI_constants.SIZE_MENU_BAR + self.plot_settings_height), tag=this_tag_plot_child_windows
                with dpg.plot(pos=(GUI_constants.SIZE_BORDER, 70), width=-1, height=-1, payload_type=GUI_constants.PAYLOAD_PLOT_DRAG, drop_callback=self._plot_drop, tag=this_tag_plots) as plot:
                    
                    dpg.add_plot_legend(horizontal=False, location=5)

                    dpg.add_plot_axis(dpg.mvXAxis, label="Time [s]", tag=self.name + label + "X_Axis", no_highlight=True, auto_fit=self.autofit_X_axis)
                    
                    
                    lookup_axis_dict = {0:dpg.mvYAxis, 1:dpg.mvYAxis2, 2:dpg.mvYAxis3}
                    y_axes = []

                    count = 0
                    for series_name, (attribute, y_axis_label, y_axis_unit, x_data, y_data) in series_dicts.items():
                        # Dont add more y axis if that axis already exists
                        #print(y_axis_label, y_axes)
                        if y_axis_unit not in y_axes:
                            y_axes.append(y_axis_unit)
                            #print(self.name + label +  "Y_Axis" + str(count))
                            y_axis = dpg.add_plot_axis(lookup_axis_dict.get(count, dpg.mvYAxis), label=y_axis_label + ' ' + y_axis_unit, tag=self.name + label +  "Y_Axis" + str(count), no_highlight=True, user_data=lookup_axis_dict.get(count, dpg.mvYAxis), auto_fit=self.autofit_Y_axis, range_fit=self.range_fit)
                            dpg.add_button(parent=this_tag_plot_settings_groups, label="Delete Axis: " + y_axis_unit, user_data=(y_axis, label), callback=self._delete_axis)
                            
                            count += 1

                        self.tag_plot_series.update({label + series_name : self.name + "_Plot_Series_" + label + series_name})
                        this_tag_plot_series = self.tag_plot_series[label + series_name]

                        dpg.add_line_series(list(x_data), list(y_data), label=series_name, parent=y_axis, tag=this_tag_plot_series) # pyright: ignore[reportPossiblyUnboundVariable]
                        dpg.add_button(label="Delete Series", user_data=(label, series_name), parent=dpg.last_item(), callback=self._delete_series)   
                                
                dpg.bind_item_theme(plot, GUI_constants.THEME_PLOT)

    def callback_num_samples(self, sender : int | str, app_data : float, user_data : str) -> None:
        """
        When num samples is changed this is called, to change the length of the deque obejcts so the plot gets longer or shorter

        user_data is the label of the plot tab
        app_data is the updated num_sample value
        """

        for series_name, (attribute, y_axis_label, y_axis_unit, x_data, y_data) in self.plot_data[user_data].items(): 
            self.plot_data[user_data][series_name] = (attribute, y_axis_label, y_axis_unit, deque(x_data, int(app_data)), deque(y_data, int(app_data)))
    
    def callback_set_value(self, sender : int | str, app_data : float, user_data : str) -> None:
        """
        When something is changed and you wish to update the attribute for that in GUI Element

        user_data is the attribute name of what to set
        app_data is the updated value
        """

        setattr(self.GUI_Element, user_data, app_data)

    def callback_lower_limit(self, sender : int | str, app_data : float, user_data : str) -> None:
        """
        Lower limit is changed

        user_data is the attribute name of what to set
        app_data is the updated value for lower limit
        """

        if isinstance(self.limits[user_data][1], tuple):
            self.limits[user_data] = (self.limits[user_data][0], (app_data, self.limits[user_data][1][1])) # pyright: ignore[reportOptionalSubscript]
        else:
            limit : LimitDataDict = {
                user_data : (self.limits[user_data][0], (app_data, 0.0))
            }

            self.limits.update(limit)
    
    def callback_upper_limit(self, sender : int | str, app_data : float, user_data : str) -> None:
        """
        Upper limit is changed

        user_data is the attribute name of what to set
        app_data is the updated value for upper limit
        """

        if isinstance(self.limits[user_data][1], tuple):
             self.limits[user_data] = (self.limits[user_data][0], (self.limits[user_data][1][0], app_data)) # pyright: ignore[reportOptionalSubscript]
        else:
            limit : LimitDataDict = {
                user_data : (self.limits[user_data][0], (0.0, app_data))
            }

            self.limits.update(limit)

    def callback_autofit_x_axis(self, sender : int | str, app_data : bool, user_data : str) -> None:
        """
        autofits the x axis for the plot passed in user_data

        app_data is the autofit bool, user_data is the tag of the plot to fit the axis
        """
        dpg.configure_item(dpg.get_item_children(user_data)[1][0], auto_fit=app_data) # type: ignore Get the X Axis by acessing through the plots children

    def callback_autofit_y_axis(self, sender : int | str, app_data : bool, user_data : str) -> None:
        """
        autofits the y axes for the plot passed in user_data

        app_data is the autofit bool, user_data is the tags of the plot to fit the axes
        """
        axes = dpg.get_item_children(user_data)[1] # pyright: ignore[reportOptionalSubscript] Will always be defined
        
        for axis in axes[1:]: # pyright: ignore[reportIndexIssue, reportGeneralTypeIssues] Will always be a list, not int as predicted
            dpg.configure_item(axis, auto_fit=app_data) # type: ignore Set the autofit on the axis

    #-------------------------------------- Help/Error Related Functions -----------------------------------------------

    def help(self, message):
        """
        Creates a ? which when hovered displays a tooltip
        """
        last_item = dpg.last_item()
        group = dpg.add_group(horizontal=True)
        dpg.move_item(last_item, parent=group)
        dpg.capture_next_item(lambda s: dpg.move_item(s, parent=group))
        t = dpg.add_text("(?)", color=[0, 255, 0])
        with dpg.tooltip(t):
            dpg.add_text(message)

#--------------New code implemented by -Agri--------------------------------------

    def show_notification(self, message: str, notification_type : str = "info") -> None:
        
        tag = f"{self.name}_Notification"

        if dpg.does_item_exist(tag):
            dpg.delete_item(tag)
        # Notification dimensions and positioning 
        width = 350
        height = 100
        margin = 20

        viewport_width = dpg.get_viewport_client_width() #Exclude Ops decorations only drawing area
        viewport_height = dpg.get_viewport_client_height()

        x = viewport_width - width - margin
        y = viewport_height - height - margin

        #Defines colours for different notificaiton types (RGB colour)

        notification_colours = {
            "info": (100,150,255),
            "success": (80,180,100),
            "warning": (255,180,50),
            "error": (220, 70, 70)
        }
        #Uses info if unknown notification type is supplied
        color = notification_colours.get(
            notification_type, 
            notification_colours ["info"]
        )
        
        with dpg.window(
            tag=tag,
            label= "Notification",
            pos= (x,y),
            width=width,
            height=height,
            modal= False,
            no_resize= True 
        ):
            dpg.add_text(message, wrap= width -20, color= color)

        self.notification_expires_at = time.monotonic()  + 4.0

    def update_notification(self) -> None:

        #Does nothing since no notification is being displayed
        if self.notification_expires_at is None:
            return

        #Check whether the current notification has expired
        if time.monotonic() >= self.notification_expires_at:
            
            tag = f"{self.name}_Notification"
            #Removes the old expired notification window
            if dpg.does_item_exist(tag):
                dpg.delete_item(tag)
            #Resets notifcation timer
            self.notification_expires_at = None

            #Display the next waiting notification, if one exists.
            if self.notification_queue:
                next_message, next_type = self.notification_queue.popleft()
                self.show_notification(next_message,next_type)
    def queue_notification(self, message:str, notification_type : str = "info") ->None:

        #Add notification to the waiting queue
        self.notification_queue.append((message, notification_type))

        #If no notification is currently displayed, show the first one
        if self.notification_expires_at is None:
            next_message, next_type = self.notification_queue.popleft()
            self.show_notification(next_message, next_type)
#-----------------------------------------------------------------------------------------
    def popup_message(self, message : str, title : str = "Error:"):
        """
        Popup so the User knows what went wrong if an error or, can be used as an information tool as well to notify user of an action
        """

        # Sometimes popup_message can be called before the GUI is finished loading from settings load errors
        # If this happens then dpg.get_text_size is not defined yet and returns none
        # Since it was not the user who caused the error we can skip the display of it as it will be in the logs anyways
        if isinstance(dpg.get_text_size(title, font=GUI_constants.FONT_MEDIUM), type(None)):
            self.GUI_Element.printer("popup_message was likely called before the GUI was finished loading. This can be caused from settings load errors.\nMessage Title: ", title, "Message Content:", message)
            self.GUI_Element.logger.log(self.GUI_Element.logger.ERROR, "popup_message was likely called before the GUI was finished loading. This can be caused from settings load errors.\nMessage Title: ", title, "Message Content:", message)
        else:
            width = 500
            height = 300

            btn_width = 100
            text_wrap_charactors = 45
            y_offset = 20
            y_step = 20

            with dpg.mutex():
                with dpg.window(width=width, height=height, show=True, modal=True, no_open_over_existing_popup=False) as popup_window:
                    x_offset = int(dpg.get_text_size(title, font=GUI_constants.FONT_MEDIUM)[0])
                    error_text = dpg.add_text(title, pos=[width//2 - x_offset//2, y_offset])
                    dpg.bind_item_font(error_text, GUI_constants.FONT_MEDIUM)
                    y_offset += 40
                    # Centers the text
                    line = ''
                    
                    for word in message.split(" "):
                        #print(word)
                        #print(line)
                        if len(line) < text_wrap_charactors:
                            line += word + ' '
                        else:
                            x_offset = int(dpg.get_text_size(line, font=GUI_constants.FONT_SMALL)[0])
                            dpg.add_text(line, pos=[width//2 - x_offset//2, y_offset])
                            line = word + ' '
                            y_offset += y_step
                    
                    x_offset = int(dpg.get_text_size(line, font=GUI_constants.FONT_SMALL)[0])
                    text = dpg.add_text(line, pos=[width//2 - x_offset//2, y_offset])
                    
                    
                    y_offset += y_step
                    dpg.add_button(label='Acknowledge', width=btn_width, callback=lambda: dpg.delete_item(popup_window), pos=[width//2-btn_width//2, y_offset + y_step])

    def popup_entry(self, title: str, message : str, ok_callback=None, code_to_add=None, width=400, height=200):
        """
        Popup to enter data for something
        """

        btn_width = 50
        text_wrap_charactors = 50
        y_offset = 20
        y_step = 20

        with dpg.mutex():
            with dpg.window(width=width, height=height, show=True, modal=True, no_open_over_existing_popup=False) as popup_window:
                x_offset = int(dpg.get_text_size(title, font=GUI_constants.FONT_MEDIUM)[0])
                error_text = dpg.add_text(title, pos=[width//2 - x_offset//2, y_offset])
                dpg.bind_item_font(error_text, GUI_constants.FONT_MEDIUM)
                y_offset += 40
                
                # Centers the text
                line = ''
                
                for word in message.split(" "):
                    #print(word)
                    #print(line)
                    if len(line) < text_wrap_charactors:
                        line += word + ' '
                    else:
                        x_offset = int(dpg.get_text_size(line, font=GUI_constants.FONT_SMALL)[0])
                        dpg.add_text(line, pos=[width//2 - x_offset//2, y_offset])
                        line = word + ' '
                        y_offset += y_step
                
                x_offset = int(dpg.get_text_size(line, font=GUI_constants.FONT_SMALL)[0])
                dpg.add_text(line, pos=[width//2 - x_offset//2, y_offset])
                y_offset += y_step

                user_data = popup_window
                if isinstance(code_to_add, Callable):
                    with dpg.group(pos=[10, y_offset]):
                        user_data_added_code = code_to_add()

                    user_data = (popup_window, user_data_added_code)

                if isinstance(ok_callback, type(None)):
                    ok_callback = lambda: dpg.delete_item(popup_window)
                
                y_offset += y_step
                dpg.add_button(label='Ok', width=btn_width, callback=ok_callback, user_data=user_data, pos=[width//3-btn_width//2, y_offset + y_step])
                dpg.add_button(label='Cancel', width=btn_width, callback=lambda: dpg.delete_item(popup_window), pos=[width*2//3-btn_width//2, y_offset + y_step])

    #-------------------------------------- GUI Update Functions -----------------------------------------------
    # These functions should be called every frame to update all things associated with the GUI Framework
    
    def update_readouts(self) -> None:
        """
        Updates the GUI readouts to reflect the new values in the GUI Element
        """
        
        for attribute in self.readouts.keys():
            
            # Update table to reflect readout values
            if self.readouts[attribute][READOUTSDICT_TYPE] == 'Analog':
                #print(getattr(self.GUI_Element, attribute))
                #print(self.readouts[attribute][READOUTSDICT_CONFIG][0])
                #print(self.readouts[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute))
                dpg.configure_item(self.tag_overview_table_readout[attribute], label=self.readouts[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute))            
            
            elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Digital' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Button':
                dpg.configure_item(self.tag_overview_table_readout[attribute], label=self.text_conversion(getattr(self.GUI_Element, attribute), self.readouts[attribute][READOUTSDICT_CONFIG][0]))    

            elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Float' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Int' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Combo' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Text' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Int' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Float':
                dpg.configure_item(self.tag_overview_table_readout[attribute], default_value=getattr(self.GUI_Element, attribute)) 

            # Update individual and controller
            for times_instantiated in range(self.build_individual_times_called + 1):
                #print(attribute + str(times_instantiated))
                #print(self.tag_readouts[attribute + str(times_instantiated)])
                #print(self.tag_readouts)

                # Checks if not simple (Means that all attr were defined) or check that the attribute is in the main readout list so it is defined when simple
                if not self.build_individual_tracker[times_instantiated] or attribute in self.main_readouts:

                    if self.readouts[attribute][READOUTSDICT_TYPE] == 'Analog':
                        dpg.configure_item(self.tag_readouts[attribute + str(times_instantiated)], label=self.readouts[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute))            
                    
                    elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Digital' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Button':
                        dpg.configure_item(self.tag_readouts[attribute + str(times_instantiated)], label=self.text_conversion(getattr(self.GUI_Element, attribute), self.readouts[attribute][READOUTSDICT_CONFIG][0]))    

                    elif self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Float' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Drag Int' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Combo' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Text' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Int' or self.readouts[attribute][READOUTSDICT_TYPE] == 'Input Float':
                        dpg.configure_item(self.tag_readouts[attribute + str(times_instantiated)], default_value=getattr(self.GUI_Element, attribute)) 
                    
                    # If any other type then does not need to be updated since they are inputs not outputs so no else here

    def update_settings(self) -> None:
        """
        Updates the GUI settings readouts to reflect the new values in the GUI Element
        """                                  

        for attribute in self.setting_readouts.keys():
            #if self.name == 'Recorder':
            #print("Tag Readouts Dict: ", self.tag_readouts)
            # Update table to reflect readout values
            if self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Analog':
                dpg.configure_item(self.tag_readouts[attribute], label=self.setting_readouts[attribute][READOUTSDICT_CONFIG][0] % getattr(self.GUI_Element, attribute))            
            
            elif self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Digital' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Button':
                dpg.configure_item(self.tag_readouts[attribute], label=self.text_conversion(getattr(self.GUI_Element, attribute), self.setting_readouts[attribute][READOUTSDICT_CONFIG][0]))    

            elif self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Drag Float' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Drag Int' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Combo' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Input Text' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Input Int' or self.setting_readouts[attribute][READOUTSDICT_TYPE] == 'Input Float':
                dpg.configure_item(self.tag_readouts[attribute], default_value=getattr(self.GUI_Element, attribute))

    def update_plots(self, update_rate : float) -> None:
        """
        Updates all plots for this GUI Element to reflect the new values
        """
        relative_time_x = (time.time() // (1/update_rate)) / update_rate - self.time_start # Round the time to a multiple of the update rate

        #axis_minmax : dict[int, list[float | bool]] = dict()

        for plot_label, series_dict in self.plot_data.items():

            #autofit_x = dpg.get_value(self.tag_plot_X_lim[plot_label])
            #autofit_y = dpg.get_value(self.tag_plot_Y_lim[plot_label])

            for series_name, (attribute, y_axis_label, y_axis_unit, x_data, y_data) in series_dict.items():
                
                # If in GUIBase caused by _plot_drop() has to get attribute from the actual GUIElement not GUIBase
                if attribute in self.plot_drop_attr:
                    GUI_Element : GUIElement = self.GUI_Element._get_GUI_element(self.plot_drop_attr[attribute][0]) # Only defined for GUIBase
                    new_y_data = getattr(GUI_Element, self.plot_drop_attr[attribute][1])
                else:
                    new_y_data = getattr(self.GUI_Element, attribute)
                
                x_data.append(relative_time_x)
                y_data.append(new_y_data)

                # Fit the data to the plot
                #x_axis_label = dpg.get_item_children(dpg.get_item_parent(dpg.get_item_parent(self.tag_plot_series[plot_label + series_name])))[1][0] # type: ignore # Get the X Axis identifier for the series by going back by series->yaxis->plot->xaxis

                dpg.configure_item(self.tag_plot_series[plot_label + series_name], x=list(x_data), y=list(y_data))
            
            
                # Removed Manual Axis fit because of bug where secondary and third axis lose the ability to move after setting the axis limits
                '''

                
                if autofit_y:
                    min_data, max_data = min(y_data), max(y_data)
                    
                    # Get the old limits
                    prev_data = axis_minmax.get(axis_label)
                    
                    if not isinstance(prev_data, type(None)): # If there are already limits, from multiple series on the same axis, we want to fit to the biggest one
                        prev_min, prev_max, _ = prev_data
                    
                        # Check if the new limits are larger or smaller than the old ones
                        if min_data < prev_min:
                            axis_minmax[axis_label][0] = min_data
                        if max_data > prev_max:
                            axis_minmax[axis_label][1] = max_data
                    else: # If no limits then set as the current
                        axis_minmax[axis_label] = [min_data, max_data, True]
                else: # If autofit not enabled, then set back to auto based on pan and zoom
                    dpg.set_axis_limits_auto(axis_label)

                if autofit_x:
                    min_data, max_data = x_data[0], x_data[-1]
                    # Get the old limits
                    prev_data = axis_minmax.get(x_axis_label)
                    
                    if not isinstance(prev_data, type(None)): # If there are already limits, from multiple series on the same axis, we want to fit to the biggest one
                        prev_min, prev_max, _ = prev_data
                    
                        # Check if the new limits are larger or smaller than the old ones
                        if min_data < prev_min:
                            axis_minmax[x_axis_label][0] = min_data
                        if max_data > prev_max:
                            axis_minmax[x_axis_label][1] = max_data
                    else: # If no limits then set as the current
                        axis_minmax[x_axis_label] = [min_data, max_data, False]

                else: # If autofit not enabled, then set back to auto based on pan and zoom
                    dpg.set_axis_limits_auto(x_axis_label)
        
        for axis, (minval, maxval, y_axis) in axis_minmax.items():
            
            if y_axis: # If its the Y axis we want a buffer above the max and min values
                # Find the offset factor to offset the plot from the min and max values
                offset_factor = max(abs(self.plot_fit_offset_factor*minval), abs(self.plot_fit_offset_factor*maxval))

                # If no offset factor because the plots are at 0, then use the offset factor as the limits
                if offset_factor == 0:
                    offset_factor = self.plot_fit_offset_factor

                dpg.set_axis_limits(axis, minval - offset_factor, maxval + offset_factor)
            else:
                dpg.set_axis_limits(axis, minval, maxval)
           '''
       
    def update_connections_img_text(self, connection_diagram_tag_dict : dict[str, str], LJ_resized_positions : dict[str, tuple[int, int]], COM_resized_positions : dict[str, list[tuple[int, int]]], COM_dict : dict[str, int]):
        """
        Draws the text on top of the connections image in the correct positions
        """
        
        # if has com port then its a serial device
        if hasattr(self.GUI_Element, "COM_port"):
            COM_port : str = self.GUI_Element.COM_port  # pyright: ignore[reportAttributeAccessIssue]

            # Try to get the position of the COM Port
            COM_number = COM_dict.get(COM_port)
            # If nothing exists then add one
            if isinstance(COM_number, type(None)):
                COM_number = len(COM_dict)
                COM_dict.update({COM_port : COM_number}) 

            pos = COM_resized_positions[str(COM_number)][0]
            
            text = dpg.get_value(connection_diagram_tag_dict['COM_text' + str(COM_number)]) 
            # If text already in that position, then add to it
            if len(text):
                text = text + ', '
            x_offset = int(dpg.get_text_size(text + COM_port, font=GUI_constants.FONT_SMALL)[0]) 
            dpg.configure_item(connection_diagram_tag_dict['COM_text' + str(COM_number)], default_value=text + COM_port, pos=(pos[0] - x_offset, pos[1]))  
            
            text_element = dpg.get_value(connection_diagram_tag_dict['element_label' + str(COM_number)])
            if len(text_element):
                text_element = text_element + ', '
            
            dpg.configure_item(connection_diagram_tag_dict['element_label' + str(COM_number)], default_value=text_element + self.name)  
        
        # DIO Device is has DIO_name attr
        elif hasattr(self.GUI_Element, "DIO_name"):
            DIO_name : str = self.GUI_Element.DIO_name # pyright: ignore[reportAttributeAccessIssue]
            
            if DIO_name in connection_diagram_tag_dict.keys(): # Check if the AIN user selected is valid
                
                pos = LJ_resized_positions[DIO_name] 
                
                text = dpg.get_value(connection_diagram_tag_dict[DIO_name])
                # If text already in that position, then add to it
                if len(text):
                    text = text + ', '

                x_offset = int(dpg.get_text_size(text + self.name, font=GUI_constants.FONT_SMALL)[0])
                dpg.configure_item(connection_diagram_tag_dict[DIO_name], default_value=text + self.name, pos=(pos[0] - x_offset, pos[1])) 
            
            else:
                self.popup_message("Selected DIO Value of: " + str(DIO_name) + " is not a valid DIO. Valid DIOs include: " + str(list(x for x in connection_diagram_tag_dict.keys() if "IO" in x)), "DIO Change Error")
                self.GUI_Element.DIO_number = self.GUI_Element.settings.DIO_number # type: ignore Set the DIO value back to the default in the settings in the constants
                self.GUI_Element.DIO_type = self.GUI_Element.settings.DIO_type # type: ignore Set the DIO type back to the default in the settings in the constants


        # AIN Device is has AIN_name attr
        elif hasattr(self.GUI_Element, "AIN_name"):
            AIN_name : str = self.GUI_Element.AIN_name # pyright: ignore[reportAttributeAccessIssue]
            
            if AIN_name in connection_diagram_tag_dict.keys(): # Check if the AIN user selected is valid
                        
                text = dpg.get_value(connection_diagram_tag_dict[AIN_name])
                if len(text):
                    text = text + ', '
                dpg.configure_item(connection_diagram_tag_dict[AIN_name], default_value=text + self.name) 
            else:
                self.popup_message("Selected AIN Value of: " + str(AIN_name) + " is not a valid AIN. Valid AINs include: " + str(list(x for x in connection_diagram_tag_dict.keys() if "AIN" in x)), "AIN Change Error")
                self.GUI_Element.AIN_number = self.GUI_Element.settings.AIN_number # type: ignore Set the AIN value back to the default in the settings in the constants

