import math

class RoboticArmSimulator:
    """
    Simulates 3-DOF Articulated Robotic Arm + Gripper claw.
    Link 1 (Shoulder) = 12.0 cm
    Link 2 (Elbow)    = 10.0 cm
    Link 3 (End/Claw) = 8.0 cm
    Calculates 3D Forward Kinematics (X, Y, Z coordinates).
    """
    def __init__(self):
        # Default rest/home angles (degrees)
        self.base = 90       # 0 to 180 (Yaw)
        self.shoulder = 60   # 0 to 180 (Pitch)
        self.elbow = 90      # 0 to 180 (Pitch)
        self.gripper = 30    # 0 (closed) to 90 (fully open)

        # Kinematic Link lengths in cm
        self.L1 = 12.0 # Shoulder
        self.L2 = 10.0 # Forearm
        self.L3 = 8.0  # Wrist/Gripper
        self.base_height = 6.0 # Base pedestal height in cm

        self.presets = {
            "home": {"base": 90, "shoulder": 60, "elbow": 90, "gripper": 30},
            "ground_pickup": {"base": 90, "shoulder": 30, "elbow": 130, "gripper": 80},
            "inspection": {"base": 90, "shoulder": 85, "elbow": 45, "gripper": 20},
            "high_reach": {"base": 90, "shoulder": 120, "elbow": 60, "gripper": 50},
            "carry": {"base": 90, "shoulder": 110, "elbow": 140, "gripper": 10}
        }

    def set_joints(self, base=None, shoulder=None, elbow=None, gripper=None):
        if base is not None:
            self.base = max(0, min(180, int(base)))
        if shoulder is not None:
            self.shoulder = max(0, min(180, int(shoulder)))
        if elbow is not None:
            self.elbow = max(0, min(180, int(elbow)))
        if gripper is not None:
            self.gripper = max(0, min(90, int(gripper)))

        return self.get_state()

    def apply_preset(self, preset_name: str):
        if preset_name in self.presets:
            p = self.presets[preset_name]
            return self.set_joints(p["base"], p["shoulder"], p["elbow"], p["gripper"])
        return self.get_state()

    def forward_kinematics(self):
        """
        Computes 3D Cartesian end-effector position (x, y, z in cm).
        """
        # Convert angles to radians
        rad_base = math.radians(self.base)
        rad_shoulder = math.radians(self.shoulder)
        rad_elbow = math.radians(self.elbow - 90.0) # Relative angle

        # Planar reach (R) and Height (Z)
        # R = L1*cos(theta1) + L2*cos(theta1 + theta2) + L3*cos(theta1 + theta2)
        theta_sum = rad_shoulder + rad_elbow
        r = (self.L1 * math.cos(rad_shoulder) + 
             self.L2 * math.cos(theta_sum) + 
             self.L3 * math.cos(theta_sum))

        z = (self.base_height + 
             self.L1 * math.sin(rad_shoulder) + 
             self.L2 * math.sin(theta_sum) + 
             self.L3 * math.sin(theta_sum))

        # 3D coordinates based on base yaw
        # base = 90 is forward (Y-positive)
        yaw = rad_base - math.pi / 2.0
        x = r * math.sin(yaw)
        y = r * math.cos(yaw)

        return {
            "x": round(x, 2),
            "y": round(y, 2),
            "z": round(z, 2),
            "reach_cm": round(r, 2)
        }

    def get_state(self):
        fk = self.forward_kinematics()
        return {
            "joints": {
                "base": self.base,
                "shoulder": self.shoulder,
                "elbow": self.elbow,
                "gripper": self.gripper
            },
            "end_effector": fk,
            "gripper_state": "OPEN" if self.gripper > 45 else "CLOSED",
            "simulated": True
        }

arm_sim = RoboticArmSimulator()
