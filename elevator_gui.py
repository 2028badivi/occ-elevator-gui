


# imports from guizero
import os
import time

from guizero import App, Box, Text, PushButton, Slider, Drawing, Picture

from motion_profile import APPROACH_SPEED, APPROACH_TIME, calculate_parabolic_speed

try:
    from gpiozero import LED, MCP3008, Motor
    from gpiozero.pins.pigpio import PiGPIOFactory
    GPIO_AVAILABLE = True
except Exception:
    GPIO_AVAILABLE = False





start_floor = 1
floor_count = 4
DEFAULT_SPEED = 50
current_floor = start_floor
motor_speed = DEFAULT_SPEED
is_running = False
pot_voltage = 0.0



# adc wiring and pinout
# NOTE: pins are configured with PHYSICAL pin numbers (the numbers printed on the
# 40 pin header). to_bcm() below translates them to the GPIO/BCM numbers that
# gpiozero expects, so the config and the library never disagree about wiring.


ADC_VREF = 3.3
MCP3008_POT_CHANNEL = 4 
IR_SENSOR_CHANNELS = {1: 0, 2: 1, 3: 2, 4: 3}
IR_DETECT_THRESHOLD = 0.35 #we weould need to calibrate this
PINCHOMETER_THRESHOLDS = [ #also need to calibrate this too
    (0.85, 4),
    (0.60, 3),
    (0.35, 2),
    (0.00, 1),
]

# the motor driver pins
MOTOR_DRIVER_IN1 = 11
MOTOR_DRIVER_IN2 = 12
FLOOR_LED_PINS = {1: 29, 2: 31, 3: 33, 4: 35}

PHYSICAL_TO_BCM = {11: 17, 12: 18, 29: 5, 31: 6, 33: 13, 35: 19}


def to_bcm(physical_pin: int) -> int:
    """physical header pin -> BCM/GPIO number"""
    try:
        return PHYSICAL_TO_BCM[physical_pin]
    except KeyError:
        raise ValueError(
            f"physical pin {physical_pin} is not mapped to a BCM GPIO number"
        ) from None





class HardwareController:
    def __init__(self):




        self.current_speed = DEFAULT_SPEED
        self.target_floor = start_floor
        self.last_target = None




        self.is_gpio = GPIO_AVAILABLE
        self.motor = None
        self.pot = None
        self.ir_sensors = {}
        self.floor_leds = {}




        if self.is_gpio:


            try:
                factory = PiGPIOFactory()
                self.pot = MCP3008(channel=MCP3008_POT_CHANNEL, pin_factory=factory)
                self.motor = Motor(
                    forward=to_bcm(MOTOR_DRIVER_IN1),
                    backward=to_bcm(MOTOR_DRIVER_IN2),
                    pwm=True,
                    pin_factory=factory,
                )



                self.floor_leds = {
                    floor: LED(to_bcm(pin), pin_factory=factory)
                    for floor, pin in FLOOR_LED_PINS.items()
                }



                self.ir_sensors = {floor: MCP3008(channel=channel, pin_factory=factory)
                    for floor, channel in IR_SENSOR_CHANNELS.items()
                }



            except Exception as exc:

                print("[the hardware] GPIO has failed to start :( :", exc)
                self.is_gpio = False








    

    def read_pinchometer_voltage(self) -> float:
        if self.is_gpio and self.pot:
            try: return float(self.pot.value) * ADC_VREF
            except Exception: return pot_voltage
        return pot_voltage



    def get_floor_from_pinchometer(self, voltage: float) -> int:
        for threshold, floor in PINCHOMETER_THRESHOLDS:
            if voltage >= threshold:
                return floor
        return 1

    def detect_floor_from_ir(self) -> int | None:
        if not self.is_gpio:
            return None
        best_floor = None
        best_reading = IR_DETECT_THRESHOLD
        for floor, sensor in self.ir_sensors.items():
            try:
                reading = float(sensor.value)
            except Exception:
                reading = 0.0
            if reading > best_reading:
                best_reading = reading
                best_floor = floor
        return best_floor

    def get_current_floor(self) -> int:
        if not self.is_gpio:
            return start_floor
        ir_floor = self.detect_floor_from_ir()
        if ir_floor is not None:
            return ir_floor
        voltage = self.read_pinchometer_voltage()
        return self.get_floor_from_pinchometer(voltage)

    def update_floor_leds(self, active_floor: int) -> None:
        if not self.is_gpio: return
        for floor, led in self.floor_leds.items(): led.value = floor == active_floor

    def floor_presence(self) -> dict:
        presence = {}
        if self.is_gpio:
            for floor, sensor in self.ir_sensors.items():
                try:
                    presence[floor] = float(sensor.value) >= IR_DETECT_THRESHOLD
                except Exception:
                    presence[floor] = False
        else:
            presence = {floor: False for floor in IR_SENSOR_CHANNELS}
        return presence

    def move_toward(self, target_floor: int, init_speed: int) -> None:
        if not self.is_gpio or self.motor is None:
            return
        
        # the speed handed in here is one step of the parabolic profile

                    

        current = self.get_floor_from_pinchometer(self.read_pinchometer_voltage())
        duty = max(0.0, min(1.0, init_speed / 100.0))
        if target_floor > current:
            self.motor.forward(duty)
        elif target_floor < current:
            self.motor.backward(duty)
        else:
            self.stop()
        self.last_target = target_floor

    def stop(self) -> None:
        if not self.is_gpio:
            return
        if self.motor is not None:
            self.motor.stop()
        self.last_target = None




#to init
hardware = HardwareController()







# here are the vars for the visual simuilation to   track the gliding and sensor state
floor_coords={1: 320, 2: 240, 3: 160, 4: 80}    
car_y = floor_coords[start_floor]

trip_target = None
trip_start_y = car_y
trip_started_at = 0.0
trip_segments = []
trip_total = 1.0





# i set these up to keep track of the state of the car and the sequence
target_floor = start_floor
sequence_queue = []
sequence_mode = False
pause_timer = 0

sequence_order = [floor for floor in range(1, floor_count + 1)]
sequence_selected = {floor: True for floor in range(1, floor_count + 1)}
sequence_tiles = {}
sequence_slots = {}
drag_state = {"floor": None, "x": 0, "y": 0, "moved": False}






#i included the stub functions, which are below
def stub_go_to_floor(floor: int) -> None:
    """
    STUB FUNCTION: this would just drive the motor until the elevator car would reach "floor"
    In the real implementation of the elevetor subsystem: send motor direction & run until floor sensor triggers.
    """
    print(f"[HARDWARE] go_to_floor({floor}) called ~ target floor {floor}")
    hardware.target_floor = floor
    hardware.move_toward(floor, motor_speed)

def stub_home() -> None:
    """
    STUB FUNCTION: This would be meant to drive car downward (vertical) until the bottom limit switch actives, and then it would reset counter to 1
    In the real implementation of the elevetor subsystem: it would just reverse the motor until limit_switch_bottom.is_pressed, and then
    reset encoder/counter to bottom floor 1.
    """
    print("[HARDWARE] home() called ~ moving toward floor 1")
    hardware.target_floor = start_floor
    hardware.move_toward(start_floor, motor_speed)

def stub_get_current_floor() -> int:
    """
    STUB FUNCTION: return the value for the actual floor number from sensors.
    In the real implementation of the elevator subsystem: it would read IR floor beacons
    and fallback to the pinchometer position reading.
    """
    floor_from_ir = hardware.detect_floor_from_ir()
    if floor_from_ir is not None:
        print(f"[HARDWARE] get_current_floor() IR detected floor {floor_from_ir}")
        return floor_from_ir

    voltage = hardware.read_pinchometer_voltage()
    actual_floor = hardware.get_floor_from_pinchometer(voltage)
    print(
        f"[HARDWARE] get_current_floor() pinchometer={voltage:.2f} V => floor {actual_floor}"
    )
    return actual_floor

def stub_run_sequence(floors: list) -> None:
    """
    STUB FUNCTION: visit each floor in `floors` list in the order as selected
    In the real implementation of the elevetor subsystem: iterate and call go_to_floor for each and just waiting for
    arrival confirmation between each of the stops.
    """
    print(f"[HARDWARE] run_sequence({floors}) called ~ starting sequence")
    if floors:
        hardware.target_floor = floors[0]
        hardware.move_toward(floors[0], motor_speed)

def stub_set_speed(value: int) -> None:
    """
    STUB FUNCTION: would pass the speed value from 0-100 to the motor controller for the Raspberry Pi.
    """
    print(f"[HARDWARE] set_speed({value}) called ~ motor PWM would now just be set to {value}%")
    hardware.current_speed = value
    if hardware.target_floor is not None:
        hardware.move_toward(hardware.target_floor, value)

def stub_stop() -> None:
    """
    STUB FUNCTION: this would immediately cuts the power to the motor power (just an emergency stop)
    """
    print("[HARDWARE] stop() called ~ the motor power would now be cut immediately")
    hardware.stop()
 #frontend logic functions are below and these would primarily cal the GUI stub functoiojns that are not connected to the backend yet 
def go_to_floor(floor: int) -> None:
    """I made this so that it would be called when a floor button is tapped."""
    global target_floor, sequence_mode
    sequence_mode = False # it would cancel the sequence mode when a manual call is made (throgh the buttons)
    target_floor = floor





    # this is what would update the GUI and let the user know whats happening
    stub_go_to_floor(floor)
    status_text.value = f"Moving to floor {floor}..."






def home() -> None:
    """I made this so that it would be called to return elevator to floor 1."""
    global target_floor, sequence_mode
    sequence_mode = False
    stub_home()


    target_floor = start_floor
    status_text.value = f"Going to home: Stopped at floor {start_floor}"



def emergency_stop() -> None:
    """I made this so that it would be called to cut the motor immediately and update status."""
    global target_floor, sequence_mode
    sequence_mode = False
    




    # i set these to find the closest floor to the car
    nearest_floor = 1
    min_diff = 9999
    
    
    
    #iterate towards the floors using the y coordinates
    for f, y in floor_coords.items():
        diff = abs(car_y - y)
        if diff < min_diff:
            min_diff = diff
            nearest_floor = f


    # so now the closest floor is the target floor (with the closest one set to the current floor)
    
    target_floor = nearest_floor
    stub_stop()
    status_text.value = "EMERGENCY STOP, motor halted"


#frontend gui code is below

def run_sequence() -> None:
    
    """I made this so that it would be called to read checked floors from the Programming Panel and run the sequence."""
    global sequence_queue, sequence_mode, target_floor
    selected = [floor_num for floor_num in sequence_order if sequence_selected[floor_num]]
    if not selected:
        prog_status.value="No floors selected."
        return
    prog_status.value=f"currently running: {selected}"
    stub_run_sequence(selected)





    sequence_queue = selected
    sequence_mode = True
    if sequence_queue:
        target_floor = sequence_queue.pop(0)
        status_text.value = f"Right now moving to floor {target_floor}..."


def on_speed_change(value)->None:
    """We would cal this whenever the speed slider moves in the GUI so that it is stayed up to date."""
    global motor_speed
    motor_speed=int(value) # the slider value is passed as a string, so I just converted it to an int for the motor speed state
    speed_label.value=f"speed: {motor_speed}%"
    stub_set_speed(motor_speed)
def reorder_sequence(order: list, floor_num: int, position: int) -> list:
    remaining = [floor for floor in order if floor != floor_num]
    position = max(0, min(position, len(remaining)))
    remaining.insert(position, floor_num)
    return remaining


def paint_sequence_tiles(hovered=None, lifted=None) -> None:
    for floor_num in sequence_order:
        slot = sequence_slots[floor_num]
        cell = sequence_tiles[floor_num]
        slot.bg = "#00bcd4" if floor_num == hovered else "#0d0d0d"
        if floor_num == lifted:
            cell.bg = "#1f4a3d"
            cell.text_color = "#4c9f76"
        elif sequence_selected[floor_num]:
            cell.bg = "#2d6a4f"
            cell.text_color = "white"
        else:
            cell.bg = "#262626"
            cell.text_color = "#777777"


def refresh_sequence_tiles() -> None:
    for position, floor_num in enumerate(sequence_order):
        sequence_slots[floor_num].grid = [position, 0]
    paint_sequence_tiles(lifted=drag_state["floor"])
    order_status.value = "order: " + "  ->  ".join(
        f"F{floor_num}" if sequence_selected[floor_num] else f"(F{floor_num})"
        for floor_num in sequence_order
    )


def floor_under_pointer(x_root: int) -> int | None:
    for floor_num in sequence_order:
        slot = sequence_slots[floor_num]
        left = slot.tk.winfo_rootx()
        if left <= x_root <= left + slot.tk.winfo_width():
            return floor_num
    return None


def begin_drag(event, floor_num: int) -> None:
    drag_state["floor"] = floor_num
    drag_state["x"] = event.x_root
    drag_state["y"] = event.y_root
    drag_state["moved"] = False
    paint_sequence_tiles(lifted=floor_num)


def drag_over(event, floor_num: int) -> None:
    if drag_state["floor"] is None:
        return
    if abs(event.x_root - drag_state["x"]) > 5 or abs(event.y_root - drag_state["y"]) > 5:
        drag_state["moved"] = True
    if not drag_state["moved"]:
        return
    paint_sequence_tiles(floor_under_pointer(event.x_root), drag_state["floor"])


def end_drag(event, floor_num: int) -> None:
    dragged = drag_state["floor"]
    drag_state["floor"] = None
    if dragged is None:
        return
    if not drag_state["moved"]:
        sequence_selected[dragged] = not sequence_selected[dragged]
        refresh_sequence_tiles()
        return
    target = floor_under_pointer(event.x_root)
    if target is not None and target != dragged:
        sequence_order[:] = reorder_sequence(sequence_order, dragged, sequence_order.index(target))
    refresh_sequence_tiles()


def bind_tile_events(widget, floor_num: int) -> None:
    widget.tk.bind("<Button-1>", lambda event: begin_drag(event, floor_num))
    widget.tk.bind("<B1-Motion>", lambda event: drag_over(event, floor_num))
    widget.tk.bind("<ButtonRelease-1>", lambda event: end_drag(event, floor_num))


def _refresh_indicator() -> None:
    # apprently if i set the color normally then it will block the event loop so i put it in a async function
    for floor_num, box in indicator_boxes.items(): 
        if floor_num == current_floor: 
            box.bg = "#2d6a4f"   
        else: box.bg = "#3a3a3a"   # I chose this to represent that it would be inactive in state, in other words represented as dark

# this is the code for the other visualizer and it will replace the delay with a glide call, it will still read from sensors
def draw_simulation() -> None:
    drawing.clear()
    


    # this one will draw the elevator shaft visual
    drawing.rectangle(30, 20, 110, 380, color="#1e1e1e", outline=True, outline_color="#555555")
    # vertical guide rails
    drawing.line(70, 20, 70, 380, color="#444444")
    


    any_sensor_active = False
    
    # this would iterate throuhh eahc of the floors sensors to render the sensor beams and the indictaor bulbs ( and the floor label text)
    for floor_num, fy in floor_coords.items():
        is_near = abs(car_y - fy) <= 15
        if is_near:
            any_sensor_active = True
            
        # sensor beam (this would be green if the car is detected there and  dim red otherwise)
        beam_color = "#00FF66" if is_near else "#442222"
        drawing.line(30, fy, 110, fy, color=beam_color)
        
        # indicator bulb (green if the car is detected there, dim red otherwise)
        light_color = "#00FF66" if is_near else "#333333"
        drawing.oval(125, fy - 6, 137, fy + 6, color=light_color)
        
        # floor label text (white if the car is detected there, dim red otherwise)
        text_color = "white" if is_near else "#aaaaaa"
        drawing.text(10, fy - 8, f"F{floor_num}", color=text_color, size=9)
        
    # this woudl update the physical sensor link staus bar
    if any_sensor_active:
        
        sensor_status_light.bg = "#00FF66"
        sensor_status_label.value = "the sensor is active"
        sensor_status_label.text_color = "#00FF66"



    else:
        
        sensor_status_light.bg = "#442222"
        sensor_status_label.value = "inactive sensor"
        sensor_status_label.text_color = "#aaaaaa"
        



    #this would draw the elevator car (just a box)
    
    #the outline lengths
    cx, cy = 70, car_y
    x1, y1 = cx - 18, cy - 20
    x2, y2 = cx + 18, cy + 20
    
    #this would colour the elevator car a cyan colour when its moving and green when it stops
    car_color = "#00bcd4" if abs(car_y - floor_coords[target_floor]) > 1.0 else "#2d6a4f"
    drawing.rectangle(x1, y1, x2, y2, color=car_color, outline=True, outline_color="white")

 


    # this is a simple direction indicator (with teh colors)
    
    if abs(car_y - floor_coords[target_floor]) > 1.0:
        


        dir_char = "▲" if car_y>floor_coords[target_floor] else "▼"



        drawing.text(cx - 5, cy - 8, dir_char, color="white",size=9)
    
    
    else:


        drawing.text(cx - 5, cy - 6, "●", color="white",size=7)






def glide_step() -> None:
    
    #the globals for status tracking of the car and stuffs


    global car_y, current_floor, target_floor, sequence_mode, sequence_queue, pause_timer, pot_voltage
    global trip_target, trip_start_y
    global trip_started_at, trip_segments, trip_total
    
    # read sensor values from hardware
    pot_voltage = hardware.read_pinchometer_voltage()

    current_floor = hardware.get_current_floor()
    hardware.update_floor_leds(current_floor)

    floor_presence = hardware.floor_presence()




    if pause_timer > 0:

        # it will pause for the duration of the timer (not per frame)


        pause_timer -= 1
        return
        
    target_y = floor_coords[target_floor]
    
    if abs(car_y - target_y) > 1.0:

        if motor_speed > 0:

            if trip_target != target_floor:
                trip_target = target_floor
                trip_start_y = car_y
                trip_start_floor = min(floor_coords, key=lambda floor: abs(floor_coords[floor] - car_y))
                trip_profile, trip_delay = calculate_parabolic_speed(trip_start_floor, target_floor)
                trip_started_at = time.monotonic()
                step_duration = trip_delay * 100.0 / max(motor_speed, 1)
                trip_segments = [
                    (profile_speed * motor_speed / 100.0, step_duration)
                    for profile_speed in trip_profile
                ]
                trip_segments.append((min(APPROACH_SPEED, motor_speed), APPROACH_TIME))
                trip_total = sum(duty * duration for duty, duration in trip_segments) or 1.0

            elapsed = time.monotonic() - trip_started_at

            speed = 0.0
            covered = 1.0
            position = 0.0
            accumulated = 0.0
            for duty, duration in trip_segments:
                if elapsed <= position + duration:
                    speed = duty
                    covered = (accumulated + duty * (elapsed - position)) / trip_total
                    break
                position += duration
                accumulated += duty * duration

            speed = max(0.0, min(100.0, speed))
            covered = max(0.0, min(1.0, covered))

            #just to make sure that it is avialable
            if GPIO_AVAILABLE:
                hardware.move_toward(target_floor, int(round(speed)))

            car_y = trip_start_y + (target_y - trip_start_y) * covered

    else:
        hardware.stop()
        trip_target = None
        if current_floor != target_floor:

            current_floor = target_floor
            
            status_text.value = f"Currently just stopped at floor {current_floor}"
            _refresh_indicator()
            
            if sequence_mode:
                if sequence_selected.get(current_floor):
                    sequence_selected[current_floor] = False
                    refresh_sequence_tiles()
                

                if sequence_queue:
                    target_floor = sequence_queue.pop(0)
                    status_text.value = f"Currently on its way to floor {target_floor}..."
                    pause_timer = 40


                else:
                    sequence_mode = False
                    prog_status.value = ""
                    status_text.value = f"The elevator car has JUST stopped at floor {current_floor}"

    any_sensor_active = any(floor_presence.values())
    if any_sensor_active:
        sensor_status_light.bg = "#00FF66"
        sensor_status_label.value = "the sensor is active"
        sensor_status_label.text_color = "#00FF66"
    else:
        sensor_status_light.bg = "#442222"
        sensor_status_label.value = "inactive sensor"
        sensor_status_label.text_color = "#aaaaaa"

    draw_simulation()




def show_panel(panel_name: str) -> None:
    """This wouild hide all of hte panels nad then show the one that was requested"""
    prog_panel.hide()
    main_panel.hide()
    settings_panel.hide()
    if panel_name == "main": main_panel.show()
    elif panel_name == "prog": prog_panel.show()
    elif panel_name == "settings": settings_panel.show()



#UI (FROM GUI ZERO) and this is where the actual GUI layout and design is created, and then the functions above are called when the buttons/sliders are interacted with by the user.
app=App(title="OCC Testbed Final Version GUI", width=640, height=480, bg="#1e1e1e") # this was adjusted from trial and error but can be changed layer for the dimensions/selection



#the containers side by side so that the controls are on the left and the visualizer is on the right
controls_box = Box(app, align="left", width=420, height="fill")
logo_box = Box(controls_box, width="fill", height=42, layout="grid")
logo_box.bg = "#ffffff"
Picture(logo_box, image=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "vcu-engineering.png"), grid=[1, 0], width=116, height=32)
Picture(logo_box, image=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "cci-central-hort.png"), grid=[2, 0], width=96, height=32)
logo_box.tk.grid_columnconfigure(0, weight=1)
logo_box.tk.grid_columnconfigure(3, weight=1)
visual_box = Box(app, align="right", width=220, height="fill")
visual_box.bg = "#121212"




nav_box =Box(controls_box,width="fill", height=70, layout="grid") # this was adjusted from trial and error but can be changed layer for the dimensions/selection
btn_nav_main=PushButton(nav_box,text="Main", grid=[0, 0], width=10, height=2, command=lambda:show_panel("main"))
 #the lamdba functin is needed to create a closure that capturees the current value of the panel name when the buton is created, otherwise it would just call show_panel with the last value of panel_name in the loop (which would be "settings" in this case) for all buttons 



btn_nav_prog=PushButton(nav_box,text="Program", grid=[1, 0], width=10, height=2,command=lambda: show_panel("prog"))
btn_nav_settings=PushButton(nav_box,text="Settings", grid=[2, 0], width=10, height=2, command=lambda: show_panel("settings"))


main_panel=Box(controls_box,width="fill",height="fill", layout="auto")



indicator_strip=Box(main_panel, width=220, height=30, layout="grid")









indicator_boxes={}



for i in range(1, floor_count+1):    #this would be meant to fill in the array using the loop
    
    
    col=i-1
    b=Box(indicator_strip,width=50,height=25,grid=[col, 0])
    b.bg = "#2d6a4f" if i == start_floor else "#3a3a3a"
    Text(b, text=f"F{i}", size=9, color="white")
    indicator_boxes[i] = b



Text(main_panel, text="")  # spacer (i added this because I figured that it was very crammed together before




# Floor buttons (Floor N down to Floor 1, top to bottom)
for i in range(floor_count, 0, -1):
    PushButton(main_panel,text=f"Floor {i}",width=20,command=lambda f=i: go_to_floor(f))
Text(main_panel ,text="")  # i searched up online how to add a spacer in guizero and it said that you can just add an empty text element, so I added this as a spacer between the floor buttons and the status text below
status_text=Text(main_panel,text=f"Stopped at floor {start_floor}", color="white", size=11)
Text(main_panel, text="")  # another one
PushButton(main_panel,text="Home",width=20,command=home)
Text(main_panel, text="")  # another spacer
PushButton(main_panel,text="Emergency Stop", width=20,command=emergency_stop
)





#prrogramming panel is below and this is where the user can select a sequence of floors for the elevator to visit, and then run that sequence, and the status text would update to show the current sequence that is being run, and then after the sequence is done, it would update the status text to show the new floor that the elevator is at after completing the sequence
prog_panel=Box(controls_box,width="fill",height="fill",layout="auto")
Text(prog_panel,text="Please pick the order for the stop sequence:",color="white",size=11)
Text(prog_panel,text="") # for the spacer
sequence_strip = Box(prog_panel, width="fill", height=64, layout="grid")
sequence_hint = Text(prog_panel, text="drag a block to set the order, tap one to skip or include that floor", color="#888888", size=9)

for floor_num in range(1, floor_count + 1):
    slot = Box(sequence_strip, grid=[floor_num - 1, 0], width=88, height=58)
    slot.bg = "#0d0d0d"
    cell = Box(slot, width=76, height=46)
    Text(cell, text="", size=4)
    cell_label = Text(cell, text=f"F{floor_num}", color="white", size=13)
    sequence_tiles[floor_num] = cell
    sequence_slots[floor_num] = slot
    for widget in (slot, cell, cell_label):
        bind_tile_events(widget, floor_num)
        widget.tk.configure(cursor="hand2")

order_status = Text(prog_panel, text="", color="#00bcd4", size=10)
refresh_sequence_tiles()


Text(prog_panel,text="") # another spacer to seperate the checkboxes from the run sequence button and the status text below
PushButton(prog_panel, text="Run the selected sequence",width=20,command=run_sequence)
Text(prog_panel,text="") # another spacer

prog_status =Text(prog_panel,text="",color="#aaaaaa",size=10)
prog_panel.hide()






#the settings panel

settings_panel=Box(controls_box,width="fill",height="fill",layout="auto")
Text(settings_panel,text="Control the motor speed", color="white", size=11) #text for the speed slider
speed_slider=Slider(settings_panel,start=0,end=100,width=300,command=on_speed_change)
speed_slider.value = DEFAULT_SPEED # this is to set the initial position of the slider to match the default speed, otherwise it would just start at 0 and then the user would have to move it to the default speed position before they can change it, which would be a bit unintuitive in my opinion, so I just set it to start at the default speed value on startup
speed_label = Text(settings_panel,text=f"Speed: {DEFAULT_SPEED}%",color="#aaaaaa",size=10)
Text(settings_panel,text="")
Text(settings_panel,text="[This is a placeholder for any future features/iteraations]",color="#555555",size=9)
Text(settings_panel,text="e.g. acceleration ramp, floor offsets",color="#444444",size=9)
settings_panel.hide()


#i need to initalize the default speed so that the stub function and the slider are syncced on startup
stub_set_speed(DEFAULT_SPEED)


# this will setup the visual simulaiton componnets in the visual box
Text(visual_box, text="simulator", color="#00bcd4", size=10, bold=True)

sensor_status_box=Box(visual_box, width=180, height=30)
sensor_status_light=Box(sensor_status_box, align="left", width=12, height=12)
sensor_status_light.bg="#442222"
sensor_status_label=Text(sensor_status_box, align="left", text="  inactive sensor", color="#aaaaaa", size=9)

drawing=Drawing(visual_box, width=200, height=380)

#this will initalize the first state of the simulation, using the code from before
draw_simulation()

#this will periodically update the physical car coordinates at 60 FPS (so that it is stable.)
app.repeat(16, glide_step)





# this would finally render the app

app.display()
