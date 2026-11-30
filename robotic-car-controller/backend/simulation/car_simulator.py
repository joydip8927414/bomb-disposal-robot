import math
import time

class CarSimulator:
    """
    Simulates 4-Wheel Mecanum Omnidirectional mobile robot kinematics.
    Provides wheel RPMs (FL, FR, RL, RR), linear velocity, heading angle, and position.
    """
    def __init__(self):
        self.direction = "stop"
        self.speed = 0          # 0 - 255
        self.emergency_stop = False
        
        # 4 Mecanum wheels RPM (Front-Left, Front-Right, Rear-Left, Rear-Right)
        self.wheel_rpms = {"FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0}
        
        # Odometry / State
        self.x = 0.0            # meters
        self.y = 0.0            # meters
        self.heading = 0.0      # degrees (0 - 360)
        self.linear_speed = 0.0 # cm/s
        self.angular_speed = 0.0# deg/s
        self.last_update = time.time()

    def set_direction(self, direction: str, speed: int = 150):
        if self.emergency_stop:
            return self.get_state()

        self.direction = direction
        self.speed = max(0, min(255, speed))
        norm_speed = (self.speed / 255.0) * 220.0  # Max ~220 RPM at 6V

        # Mecanum Wheel Kinematics Matrix:
        # V_FL = Vx - Vy - omega*(lx+ly)
        # V_FR = Vx + Vy + omega*(lx+ly)
        # V_RL = Vx + Vy - omega*(lx+ly)
        # V_RR = Vx - Vy + omega*(lx+ly)
        if direction == "stop":
            self.wheel_rpms = {"FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0}
            self.linear_speed = 0.0
            self.angular_speed = 0.0
        elif direction == "forward":
            self.wheel_rpms = {"FL": norm_speed, "FR": norm_speed, "RL": norm_speed, "RR": norm_speed}
            self.linear_speed = (self.speed / 255.0) * 45.0  # cm/s
            self.angular_speed = 0.0
        elif direction == "backward":
            self.wheel_rpms = {"FL": -norm_speed, "FR": -norm_speed, "RL": -norm_speed, "RR": -norm_speed}
            self.linear_speed = -(self.speed / 255.0) * 45.0
            self.angular_speed = 0.0
        elif direction == "left": # Strafe left
            self.wheel_rpms = {"FL": -norm_speed, "FR": norm_speed, "RL": norm_speed, "RR": -norm_speed}
            self.linear_speed = (self.speed / 255.0) * 35.0
            self.angular_speed = 0.0
        elif direction == "right": # Strafe right
            self.wheel_rpms = {"FL": norm_speed, "FR": -norm_speed, "RL": -norm_speed, "RR": norm_speed}
            self.linear_speed = (self.speed / 255.0) * 35.0
            self.angular_speed = 0.0
        elif direction == "forward_left":
            self.wheel_rpms = {"FL": 0.0, "FR": norm_speed, "RL": norm_speed, "RR": 0.0}
            self.linear_speed = (self.speed / 255.0) * 32.0
            self.angular_speed = 0.0
        elif direction == "forward_right":
            self.wheel_rpms = {"FL": norm_speed, "FR": 0.0, "RL": 0.0, "RR": norm_speed}
            self.linear_speed = (self.speed / 255.0) * 32.0
            self.angular_speed = 0.0
        elif direction == "backward_left":
            self.wheel_rpms = {"FL": -norm_speed, "FR": 0.0, "RL": 0.0, "RR": -norm_speed}
            self.linear_speed = -(self.speed / 255.0) * 32.0
            self.angular_speed = 0.0
        elif direction == "backward_right":
            self.wheel_rpms = {"FL": 0.0, "FR": -norm_speed, "RL": -norm_speed, "RR": 0.0}
            self.linear_speed = -(self.speed / 255.0) * 32.0
            self.angular_speed = 0.0
        elif direction == "rotate_left":
            self.wheel_rpms = {"FL": -norm_speed, "FR": norm_speed, "RL": -norm_speed, "RR": norm_speed}
            self.linear_speed = 0.0
            self.angular_speed = -(self.speed / 255.0) * 75.0  # deg/s
        elif direction == "rotate_right":
            self.wheel_rpms = {"FL": norm_speed, "FR": -norm_speed, "RL": norm_speed, "RR": -norm_speed}
            self.linear_speed = 0.0
            self.angular_speed = (self.speed / 255.0) * 75.0

        return self.get_state()

    def set_joystick(self, x: float, y: float):
        """
        Calculates holonomic drive vectors based on x (-1 to 1) and y (-1 to 1) joystick input.
        """
        if self.emergency_stop:
            return self.get_state()

        magnitude = math.sqrt(x*x + y*y)
        if magnitude < 0.08:
            return self.set_direction("stop", 0)

        speed = int(min(1.0, magnitude) * 255)
        # Angle in degrees
        angle = math.degrees(math.atan2(y, x)) # -180 to 180

        # Mecanum vector decomposition
        # y is forward (+), x is strafe right (+)
        vx = y   # forward/backward
        vy = x   # left/right

        norm_speed = (speed / 255.0) * 220.0
        fl = (vx - vy) * norm_speed
        fr = (vx + vy) * norm_speed
        rl = (vx + vy) * norm_speed
        rr = (vx - vy) * norm_speed

        self.speed = speed
        self.direction = f"vector_{int(angle)}deg"
        self.wheel_rpms = {
            "FL": round(fl, 1),
            "FR": round(fr, 1),
            "RL": round(rl, 1),
            "RR": round(rr, 1)
        }
        self.linear_speed = (speed / 255.0) * 45.0
        return self.get_state()

    def trigger_emergency_stop(self):
        self.emergency_stop = True
        self.direction = "emergency_stopped"
        self.speed = 0
        self.wheel_rpms = {"FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0}
        self.linear_speed = 0.0
        self.angular_speed = 0.0
        return self.get_state()

    def reset_emergency_stop(self):
        self.emergency_stop = False
        self.direction = "stop"
        return self.get_state()

    def update_odometry(self):
        now = time.time()
        dt = now - self.last_update
        self.last_update = now

        if self.linear_speed != 0.0 or self.angular_speed != 0.0:
            self.heading = (self.heading + self.angular_speed * dt) % 360.0
            rad = math.radians(self.heading)
            dist_m = (self.linear_speed / 100.0) * dt
            self.x += dist_m * math.cos(rad)
            self.y += dist_m * math.sin(rad)

    def get_state(self):
        self.update_odometry()
        return {
            "direction": self.direction,
            "speed": self.speed,
            "emergency_stop": self.emergency_stop,
            "wheel_rpms": self.wheel_rpms,
            "linear_speed_cms": round(self.linear_speed, 2),
            "angular_speed_degs": round(self.angular_speed, 2),
            "heading": round(self.heading, 1),
            "position": {"x": round(self.x, 3), "y": round(self.y, 3)},
            "simulated": True
        }

car_sim = CarSimulator()
