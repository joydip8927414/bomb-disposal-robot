import os
import sys
import threading

# Reuse pure mathematical kinematics simulators (no physical hardware imports)
REPO_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if REPO_BACKEND_DIR not in sys.path:
    sys.path.append(REPO_BACKEND_DIR)

from simulation.arm_simulator import RoboticArmSimulator
from simulation.car_simulator import CarSimulator


class DemoSimulationService:
    """
    Isolated in-memory simulation state for online demonstration mode.
    Strictly decoupled from physical ESP32 hardware, GPIO, UART, and SQLite DB writes.
    """

    def __init__(self):
        self._lock = threading.RLock()
        self.car_sim = CarSimulator()
        self.arm_sim = RoboticArmSimulator()

    def move_car(self, direction: str, speed: int = 150):
        with self._lock:
            return self.car_sim.set_direction(direction, speed)

    def move_joystick(self, x: float, y: float):
        with self._lock:
            return self.car_sim.set_joystick(x, y)

    def move_arm(self, base=None, shoulder=None, elbow=None, gripper=None):
        with self._lock:
            return self.arm_sim.set_joints(base=base, shoulder=shoulder, elbow=elbow, gripper=gripper)

    def apply_arm_preset(self, preset_name: str):
        with self._lock:
            if preset_name not in self.arm_sim.presets:
                return None
            return self.arm_sim.apply_preset(preset_name)

    def get_available_presets(self):
        return list(self.arm_sim.presets.keys())

    def emergency_stop(self):
        with self._lock:
            return self.car_sim.trigger_emergency_stop()

    def reset_emergency_stop(self):
        with self._lock:
            return self.car_sim.reset_emergency_stop()

    def reset_all(self):
        with self._lock:
            self.car_sim.reset_emergency_stop()
            self.car_sim.set_direction("stop", 0)
            self.car_sim.x = 0.0
            self.car_sim.y = 0.0
            self.car_sim.heading = 0.0
            self.arm_sim.apply_preset("home")
            return self.get_status()

    def step_and_get_telemetry(self):
        with self._lock:
            car_state = self.car_sim.get_state()
            arm_state = self.arm_sim.get_state()
            speed = car_state["speed"]
            current_a = round(0.45 + (speed / 255.0) * 1.15, 2) if not car_state["emergency_stop"] else 0.2
            voltage = round(max(10.8, 12.2 - (current_a * 0.14)), 2)
            pct = max(0, min(100, int(round(((voltage - 10.5) / 2.1) * 100))))
            return {
                "battery": {
                    "percentage": pct,
                    "voltage": voltage,
                    "cell_count": 3,
                    "status": "SIMULATED",
                    "simulated": True,
                },
                "power": {
                    "current_draw_a": current_a,
                    "power_w": round(voltage * current_a, 1),
                    "simulated": True,
                },
                "motion": {
                    **car_state,
                    "simulated": True,
                },
                "arm": {
                    **arm_state,
                    "simulated": True,
                },
                "thermal": {
                    "mcu_temp_c": round(36.5 + (speed / 255.0) * 4.2, 1),
                    "motor_driver_temp_c": round(38.0 + (speed / 255.0) * 6.5, 1),
                    "simulated": True,
                },
                "simulated": True,
                "demo_mode": True,
            }

    def get_status(self):
        with self._lock:
            return {
                "simulation_only": True,
                "demo_mode": True,
                "read_only": True,
                "physical_actuators_connected": False,
                "car": self.car_sim.get_state(),
                "arm": self.arm_sim.get_state(),
                "available_arm_presets": self.get_available_presets(),
            }


demo_sim = DemoSimulationService()
