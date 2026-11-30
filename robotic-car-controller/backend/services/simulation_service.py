import threading
from simulation.car_simulator import car_sim
from simulation.arm_simulator import arm_sim
from services.db_service import add_log


class SimulationService:
    """
    Thread-safe facade over CarSimulator and RoboticArmSimulator.
    Guarantees physical actuation remains disconnected (simulation mode only).
    """

    def __init__(self):
        self._lock = threading.RLock()

    def move_car(self, direction: str, speed: int = 150):
        with self._lock:
            state = car_sim.set_direction(direction, speed)
            add_log("INFO", "SIMULATION", f"Simulated car move: {direction} (speed {speed})", {"direction": direction, "speed": speed})
            return state

    def move_joystick(self, x: float, y: float):
        with self._lock:
            return car_sim.set_joystick(x, y)

    def move_arm(self, base=None, shoulder=None, elbow=None, gripper=None):
        with self._lock:
            state = arm_sim.set_joints(base=base, shoulder=shoulder, elbow=elbow, gripper=gripper)
            add_log("INFO", "SIMULATION", "Simulated arm joint positions updated", state["joints"])
            return state

    def apply_arm_preset(self, preset_name: str):
        with self._lock:
            if preset_name not in arm_sim.presets:
                return None
            state = arm_sim.apply_preset(preset_name)
            add_log("INFO", "SIMULATION", f"Simulated arm preset applied: {preset_name}")
            return state

    def get_available_presets(self):
        return list(arm_sim.presets.keys())

    def emergency_stop(self):
        with self._lock:
            car_state = car_sim.trigger_emergency_stop()
            add_log("ERROR", "SAFETY", "EMERGENCY STOP TRIGGERED! Simulated actuators locked.")
            return car_state

    def reset_emergency_stop(self):
        with self._lock:
            car_state = car_sim.reset_emergency_stop()
            add_log("WARNING", "SAFETY", "Emergency stop reset. Simulated drive re-enabled.")
            return car_state

    def reset_all(self):
        with self._lock:
            car_sim.reset_emergency_stop()
            car_sim.set_direction("stop", 0)
            car_sim.x = 0.0
            car_sim.y = 0.0
            car_sim.heading = 0.0
            arm_sim.apply_preset("home")
            add_log("INFO", "SIMULATION", "Simulation state reset to home defaults.")
            return self.get_status()

    def get_status(self):
        with self._lock:
            return {
                "simulation_only": True,
                "physical_actuators_connected": False,
                "car": car_sim.get_state(),
                "arm": arm_sim.get_state(),
                "available_arm_presets": self.get_available_presets(),
            }


simulation_service = SimulationService()
