"""
from multiprocessing import Process, Pipe

def f(conn):
    for i in range(3):
        conn.send([42, None, 'hello'])
    conn.close()

if __name__ == '__main__':
    parent_conn, child_conn = Pipe()
    p = Process(target=f, args=(child_conn,))
    p.start()
    
    for i in range(10):
        print(parent_conn.recv())   # prints "[42, None, 'hello']"
    p.join()

import time

import random

from multiprocessing import Process, Manager

def f(d, l):

    while True:
        d[1] = random.random()
        d['2'] = random.random()
        d[0.25] = random.random()
        time.sleep(500/1000)

if __name__ == '__main__':
    with Manager() as manager:
        d = manager.dict()
        l = manager.list(range(10))

        p = Process(target=f, args=(d, l))
        p.start()

        while True:
            time.sleep(1)
            print(d)
            print(l)

        p.join()
""" 
"""
from datetime import datetime

data = {1, 2}

for i in data:
    print('hi')

print(datetime.now())

register = [1, 2, 3]
to_read = [1]
if isinstance(register, list):
    for reg in register:
        to_read.append(reg)
else:
    to_read.append(register)
print(to_read)
"""

"""
import time

data_to_write = [
    "		- Need to add like before",
	"	- Also want to record into a file",
	"	- Probably needs its own process, or may be ok to do it in the GUI since that has all the information already and sending would take the same amount of time as just logging the data itself",
	"	- Probably not true and would be faster to pipe it out to another process",
	"	- Recording process can be started in runtime and stops IE joins main back unlike others which are always open.",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    "		- Need to add like before",
    
]

f = open('hi.txt', "a")
t = time.time()
f.write('\t'.join(str(x) for x in data_to_write) + '\n')
stop = time.time()
f.close()

print('Time taken: ', (stop - t)*1000)
"""

"""
import inspect
import json

class MyClass(object):
    a = '12'
    b = '34'
    def myfunc(self):
        return self.a
    
class constants:
    a = '12'
    b = 1


# Loading a .json file in

variables = [(key, value) for (key, value) in MyClass.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))]

print(variables)

with open('settings.json', 'r') as json_file:
    
    json_object = json.load(json_file)
    print(json_object)

    settings_to_change = None
    
    for (attribute, saved_value) in dict(json_object['Main Process']).items():
        setattr(MyClass, attribute, saved_value)
            
variables = [(key, value) for (key, value) in MyClass.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))]

print(variables)

# Saving data to a json

MyClass.a = 'ello'

variables = [(key, value) for (key, value) in MyClass.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))]
variables_const = [(key, value) for (key, value) in constants.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))]

print('vars: ', variables)
print('consts: ', variables_const)


filtered_class_dict = {key : value for (key, value) in MyClass.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))}
filtered_constants_dict = {key : value for (key, value) in constants.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))}

json_object = {key : value for (key, value) in filtered_class_dict.items() if (filtered_constants_dict.get(key) != value)}

print(json_object)

with open('settings.json', 'w') as json_file:     
    json_object = json.dump({"Main Process" : json_object}, json_file, indent=4)

    print(json_object)

"""
"""
import constants

test = False

class Settings(constants.Settings.IO):

    def __init__(self):
        self.test = test

Settes = Settings()

Settes.JSON_LOC = 'hi'

print({key : value for (key, value) in Settings.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))})

print({key : value for (key, value) in Settes.__dict__.items() if (not key.startswith('__') and not key.endswith('__') and not callable(value))})


print(Settes.__class__.__name__)
"""
"""
import constants

from utilities.settings import Settings as Setting

class Settings(constants.Settings.IO, Setting):
    pass

print(Settings.JSON_LOC)
"""

"""
list1 = ['hi', 'no']

list2 = list1

list2[0] = 'updated'

print(list1[0])
"""
"""
class x():
    def __init__(self):
        self.y = 1
        self.x = 2

    def f(self, a, b, c):
        return self.y + self.x + a + b + c

print(x.f.__code__.co_varnames) #f.__code__.co_varnames, co_cellvars
"""

is_alive = lambda : False

print(is_alive())

class PWM:
    def __init__(self, mainframe, **kwargs):        
        
        # Position
        self.mainframe = mainframe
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
        self.Switch_Position = "11001111"
        self.DIO_Value = 0

        self.CLOCK_DVISORS = [1, 2, 4, 8, 16, 32, 64, 256] #Valid Clock Divider settings
        self.CLOCK_SPEED = 100*10**6 # 100MHz Clock
        self.MAX_RPM = 1000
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
        
        # Initializing Variable Types
        self.Duty_Cycle_Disp = StringVar()
        Duty_Cycle_entry = ttk.Entry(mainframe, width=8, textvariable=self.Duty_Cycle_Disp)
        Duty_Cycle_entry.grid(column=2+self.COL_START, row=8+self.ROW_START, sticky=(W, E))
        self.Duty_Cycle_Disp.set(self.Duty_Cycle)

        self.Frequency_Disp = StringVar()
        Frequency_entry = ttk.Entry(mainframe, width=7, textvariable=self.Frequency_Disp)
        Frequency_entry.grid(column=2+self.COL_START, row=5+self.ROW_START, sticky=(W, E))
        self.Frequency_Disp.set(self.Frequency)

        self.RPM_Disp = DoubleVar()
        RPM_entry = ttk.Entry(mainframe, width=7, textvariable=self.RPM_Disp)
        RPM_entry.grid(column=2+self.COL_START, row=6+self.ROW_START, sticky=(W, E))
        self.RPM_Disp.set(self.RPM)
        RPM_slider = Scale(mainframe, variable=self.RPM_Disp, command=self.RPM_Update, orient='horizontal', from_=0, to=1000)
        RPM_slider.grid(column=2+self.COL_START, row=7+self.ROW_START, sticky=(W, E))

        self.Switch_Position_Disp = StringVar()
        Switch_Position_entry = ttk.Entry(mainframe, width=7, textvariable=self.Switch_Position_Disp)
        Switch_Position_entry.grid(column=2+self.COL_START, row=2+self.ROW_START, sticky=(W, E))
        self.Switch_Position_Disp.set(self.Switch_Position)

        self.Pulse_Per_Rev = self.PPR_Get()
        
        self.PWM_Update()
        
        self.DIO_Value_Disp = StringVar()
        self.Motor_Enable_Disp = StringVar()
        self.Motor_Dir_Disp = StringVar()


        # Initializing Buttons, Textvariables (Display Variables, which change as thier values do) and Static Text
        ttk.Button(mainframe, textvariable=self.Motor_Enable_Disp, command=self.Enable_Motor).grid(column=2+self.COL_START, row=3, sticky=W)
        ttk.Button(mainframe, textvariable=self.Motor_Dir_Disp, command=self.Dir_Motor).grid(column=2+self.COL_START, row=4, sticky=W)
        
        ttk.Button(mainframe, text="Update", command=self.PPR_Update).grid(column=3+self.COL_START, row=2, sticky=W)
        ttk.Button(mainframe, text="Update", command=self.Freq_Update).grid(column=3+self.COL_START, row=5, sticky=W)
        ttk.Button(mainframe, text="Update", command=self.RPM_Update).grid(column=3+self.COL_START, row=6, sticky=W)
        ttk.Button(mainframe, text="Update", command=self.DC_Update).grid(column=3+self.COL_START, row=8, sticky=W)
        
        # Organization
        ttk.Label(mainframe, text="Inputs:").grid(column=1+self.COL_START, row=1+self.ROW_START, sticky=E)
        ttk.Label(mainframe, text="Output:").grid(column=1+self.COL_START, row=9+self.ROW_START, sticky=E)

        # Current IO
        ttk.Label(mainframe, textvariable=self.DIO_Value_Disp).grid(column=2+self.COL_START, row=10+self.ROW_START, sticky=(W, E))

        # Motor Enable
        ttk.Label(mainframe, text="ON/OFF").grid(column=3+self.COL_START, row=3+self.ROW_START, sticky=(E))
        ttk.Label(mainframe, text="Enable").grid(column=1+self.COL_START, row=3+self.ROW_START, sticky=(E))

        # Motor Dir
        ttk.Label(mainframe, text="Back/Fore").grid(column=3+self.COL_START, row=4+self.ROW_START, sticky=(E))
        ttk.Label(mainframe, text="Direction").grid(column=1+self.COL_START, row=4+self.ROW_START, sticky=(E))

        # Input Entry
        ttk.Label(mainframe, text="Stepper Switch State").grid(column=1+self.COL_START, row=2+self.ROW_START, sticky=E)
        ttk.Label(mainframe, text="Frequency (Hz):").grid(column=1+self.COL_START, row=5+self.ROW_START, sticky=E)
        ttk.Label(mainframe, text="RPM:").grid(column=1+self.COL_START, row=6+self.ROW_START, sticky=E)
        ttk.Label(mainframe, text="Duty Cycle (%):").grid(column=1+self.COL_START, row=8+self.ROW_START, sticky=E)
        
        # Output
        ttk.Label(mainframe, text="DIO State:").grid(column=1+self.COL_START, row=10+self.ROW_START, sticky=E)

        RPM_entry.focus() # Automatically have frequency block focused (Cursor already clicked)

        # Initialize Defaults

        self.Current_DIO_State()
        self.Enable_Motor()
        self.Dir_Motor()
        
    def Pullup_Conversion(self, value):
        if value == 1:
            return "LOW"
        elif value == 0:
            return "HIGH"
        else:
            print("Invalid Input")
            return "INVALID RESULT"
    
    def Dir_Conversion(self, value):
        if value == 1:
            return "Backwards"
        elif value == 0:
            return "Forwards"
        else:
            print("Invalid Input")
            return "INVALID RESULT"
    
    def Enable_Conversion(self, value):
        if value == 1:
            return "OFF"
        elif value == 0:
            return "ON"
        else:
            print("Invalid Input")
            return "INVALID RESULT"

    def Freq_Update(self):
        self.Frequency = float(self.Frequency_Disp.get())
        self.PWM_Update(self, "Freq")

    def RPM_Update(self, RPM_Slider = None):
        if isinstance(RPM_Slider, type(None)):
            self.RPM = float(self.RPM_Disp.get())
        else:
            self.RPM = float(RPM_Slider)
            self.RPM_Disp.set(self.RPM)

        self.PWM_Update(self, "RPM")

    def DC_Update(self):
        self.Duty_Cycle = float(self.Duty_Cycle_Disp.get())
        self.PWM_Update(self, "DC")

    def PPR_Update(self):
        self.Switch_Position = self.Switch_Position_Disp.get()
        self.Current_Check()
        self.PWM_Update(self, "PPR")
        
    
    def Current_Check(self):
        #print(int(self.Switch_Position.get()[0:2], 2))
        if self.CURRENT_MAX >= int(self.Switch_Position[0:2], 2):
            PPR = self.Switch_Position[-5:]
            self.Switch_Position = "001" + PPR
            print("Current Draw set too High Motor Maximum is 3A")
            

    def PPR_Get(self):
        #print(self.Switch_Position.get()[-4:])
        return self.PPR_LUT[int(self.Switch_Position[-4:], 2)]

    def PWM_Update(self, *args):
        try:
            try:
                Type = args[1]
            except:
                Type = "ALL"

            
            """
            PWM Works by setting the freq and duty
            DIO#_EF_ENABLE: 0 = Disable, 1 = Enable
            DIO#_EF_INDEX: 0 <- Specifies PWM mode
            DIO#_EF_CONFIG_A: When the specified clocks source's count matches this value, the line will transition from high to low.
            DIO#_EF_OPTIONS: Bits 0-2 specify which clock source to use ... b000 for Clock0, b001 for
            Clock1, and b010 for Clock2. All other bits are reserved and should be set to 0.
                CLOCK0: 32-bit
                CLOCK1: 16-bit
                CLOCK2: 16-bit
            Clock setup (Example here is 10Hz):
            DIO_EF_CLOCK0_ENABLE = 0
            DIO_EF_CLOCK0_DIVISOR = 16 # 100 MHz / 16 = 6.25MHz
            DIO_EF_CLOCK0_ROLL_VALUE = 625000
            DIO_EF_CLOCK0_ENABLE = 1
            """

            self.Pulse_Per_Rev = self.PPR_Get()
            
            self.Duty_Cycle = self.DC_Check(self.Duty_Cycle)

            if Type == "Freq":
                self.RPM = self.RPM_Check(self.Freq_to_RPM(self.Frequency))
                self.Frequency = self.RPM_to_Freq(self.RPM)

            else:
                self.RPM = self.RPM_Check(self.RPM)
                self.Frequency = self.RPM_to_Freq(self.RPM)
        
            Desired_Clock_Divisor = self.CLOCK_SPEED/self.Frequency # Find Clock Dividor for desired freq

            Clock_Divider_Setting = self.find_largest(self.CLOCK_DVISORS, Desired_Clock_Divisor) # Find the biggeest one

            Clock_Roll = int((self.CLOCK_SPEED/Clock_Divider_Setting)/self.Frequency) # Find clock roll for the desired clock divider chosen

            PWM_ROLLOVER = int((self.Duty_Cycle/100)*Clock_Roll) # Find the Duty Cycle Roll value

            ljm.eWriteName(handle, "DIO_EF_CLOCK1_ENABLE", 0) #Disables clock to change clock properties
            ljm.eWriteName(handle, "DIO_EF_CLOCK1_DIVISOR", Clock_Divider_Setting) # 100 MHz Core Clock / 16 = 6.25MHz
            ljm.eWriteName(handle, "DIO_EF_CLOCK1_ROLL_VALUE", Clock_Roll) # Set roll to 0.625M, so repeats every 10Hz
            ljm.eWriteName(handle, "DIO_EF_CLOCK1_ENABLE", 1) # Clock Re-enable
            
            ljm.eWriteName(handle, "DIO"+str(self.DIO_NUM_PWM)+"_EF_ENABLE", 0) # Disable before changing, 0 = Disable, 1 = Enable PWM
            ljm.eWriteName(handle, "DIO"+str(self.DIO_NUM_PWM)+"_EF_INDEX", 0) # 0 <- Specifies PWM mode
            ljm.eWriteName(handle, "DIO"+str(self.DIO_NUM_PWM)+"_EF_CONFIG_A", PWM_ROLLOVER) #When the specified clocks source's count matches this value
            ljm.eWriteName(handle, "DIO"+str(self.DIO_NUM_PWM)+"_EF_OPTIONS", 0b001) # Bits 0-2 specify which clock source to use ... b000 for Clock0, b001 for Clock1 etc...
            ljm.eWriteName(handle, "DIO"+str(self.DIO_NUM_PWM)+"_EF_ENABLE", 1) #0 = Disable, 1 = Enable PWM
            
            global Update_PD
            Update_PD = True

            #print(PWM_ROLLOVER)

        except ValueError:
            print("Invalid Input")

    def RPM_to_Freq(self, RPM):
        return self.Pulse_Per_Rev*(RPM/60)
        
    def Freq_to_RPM(self, freq):
        return (freq/self.Pulse_Per_Rev)*60

    def DC_Check(self, dc):
        if dc > 100:
            dc = 100
            print("Invalid Duty Cycle, choose between 0-100%")
        elif dc < 0:
            dc = 0
            print("Invalid Duty Cycle, choose between 0-100%")

        return dc

    def RPM_Check(self, RPM):
        if RPM > self.MAX_RPM:
            RPM = 100
            print("Invalid RPM, Max is 1000")
        elif RPM <= 0:
            print("Minimum RPM is >0, to reverse change the Direction, to Stop spinning Press Enable")
            self.Enable_Motor(1) # 1 diasables motor since pull-down inversion
            RPM = 1
        return RPM
    
    def Current_DIO_State(self):
        #print("{:08b}".format(int(ljm.eReadName(handle, "FIO_STATE"))))
        self.DIO_Value = (int(ljm.eReadName(handle, "FIO_STATE")) & 1<<int(self.DIO_NUM_PWM))>>int(self.DIO_NUM_PWM) # Reads Current Output state of FIO+self.DIO_NUM
        #self.mainframe.after(10, self.Current_DIO_State)

    
    def Enable_Motor(self, enable=None):
        global Update_PD
        Update_PD = True

        if isinstance(enable, type(None)):
            if self.Motor_Enable == 0:
                ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Enable), 1)
                self.Motor_Enable = 1
            else:
                ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Enable), 0)
                self.Motor_Enable = 0
        else:
            ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Enable), enable)    

    def Dir_Motor(self, dir=None):
        global Update_PD
        Update_PD = True

        if isinstance(dir, type(None)):
            if self.Motor_Dir == 0:
                ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Dir), 1)
                self.Motor_Dir = 1
            else:
                ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Dir), 0)
                self.Motor_Dir = 0
        else:
            ljm.eWriteName(handle, "FIO"+str(self.DIO_NUM_Dir), dir) 


    def find_largest(self, array, value):
        array = np.asarray(array)
        idx = array[(array - value) < 0].argmax()
        return array[idx]

    def Disp_Update(self):
        self.DIO_Value_Disp.set(self.Pullup_Conversion(self.DIO_Value)) # Reads Current Output state of FIO+self.DIO_NUM
    
    def Disp_Update_Inputs(self):
        self.Motor_Enable_Disp.set(self.Enable_Conversion(self.Motor_Enable))
        self.Motor_Dir_Disp.set(self.Dir_Conversion(self.Motor_Dir))
        self.Switch_Position_Disp.set(self.Switch_Position)
        self.Frequency_Disp.set(round(self.Frequency, 2))
        self.Duty_Cycle_Disp.set(round(self.Duty_Cycle, 2))
        self.RPM_Disp.set(round(self.RPM, 2))