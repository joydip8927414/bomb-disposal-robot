from collections import deque
import math
import threading
import time
from config import Config
from services.camera_service import camera_service
from services.detection_service import detection_service
from services.simulation_service import simulation_service


class TelemetryService:
    """
    Aggregates actual measured camera/inference metrics alongside clearly labeled
    simulated chassis & arm telemetry. Never fabricates camera or detection metrics.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._history = deque(maxlen=40)
        self._start_time = time.time()

    def get_current_snapshot(self):
        now = time.time()
        elapsed = now - self._start_time
        sim_status = simulation_service.get_status()
        car_state = sim_status["car"]
        arm_state = sim_status["arm"]
        cam_status = camera_service.get_status()
        det_metrics = detection_service.get_metrics()

        # Simulated 3S LiPo battery & thermal model (deterministic, no random fake spikes)
        base_voltage = 12.3 - (elapsed * 0.0002)
        voltage = max(10.5, round(base_voltage - (car_state["speed"] / 255.0) * 0.25, 2))
        battery_pct = max(5, min(100, int(((voltage - 10.5) / (12.6 - 10.5)) * 100)))

        base_current = 0.35
        motor_current = (car_state["speed"] / 255.0) * 1.6
        total_current = round(base_current + motor_current, 2)
        mcu_temp = round(38.0 + (car_state["speed"] / 255.0) * 8.0 + math.sin(elapsed * 0.1) * 0.8, 1)

        timestamp_str = time.strftime("%H:%M:%S", time.localtime(now))

        snapshot = {
            "timestamp": timestamp_str,
            "epoch": now,
            "data_classification": {
                "battery": "SIMULATED",
                "motion": "SIMULATED",
                "arm": "SIMULATED",
                "thermal": "SIMULATED",
                "camera": "MEASURED",
                "detection": "MEASURED",
                "server": "MEASURED",
            },
            "measured": {
                "uptime_seconds": round(elapsed, 1),
                "camera_connected": cam_status["connected"],
                "camera_state": cam_status["connection_state"],
                "camera_fps": cam_status["fps"],
                "inference_fps": det_metrics["inference_fps"],
                "inference_latency_ms": det_metrics["inference_latency_ms"],
                "resolution": cam_status["resolution"],
                "model_name": det_metrics["model_name"],
                "detected_count": det_metrics["detected_count"],
                "simulation_mode": Config.SIMULATION_MODE,
            },
            "battery": {
                "percentage": battery_pct,
                "voltage": voltage,
                "cell_count": 3,
                "status": "NORMAL" if battery_pct > 20 else "LOW_BATTERY",
                "simulated": True,
            },
            "power": {
                "current_draw_a": total_current,
                "power_w": round(voltage * total_current, 2),
                "simulated": True,
            },
            "connectivity": {
                "wifi_status": "CONNECTED" if cam_status["connected"] else "DISCONNECTED",
                "camera_connected": cam_status["connected"],
                "camera_state": cam_status["connection_state"],
                "fps": cam_status["fps"],
            },
            "motion": car_state,
            "arm": arm_state,
            "thermal": {
                "mcu_temp_c": mcu_temp,
                "motor_driver_temp_c": round(mcu_temp + 4.2, 1),
                "simulated": True,
            },
            "simulated": True,
        }

        with self._lock:
            self._history.append(
                {
                    "time": timestamp_str,
                    "voltage": voltage,
                    "battery": battery_pct,
                    "current": total_current,
                    "speed": car_state["speed"],
                    "rpm_fl": abs(car_state["wheel_rpms"]["FL"]),
                    "rpm_fr": abs(car_state["wheel_rpms"]["FR"]),
                    "temp": mcu_temp,
                }
            )

        return snapshot

    def get_history(self):
        with self._lock:
            if self._history:
                return list(self._history)
        self.get_current_snapshot()
        with self._lock:
            return list(self._history)


telemetry_service = TelemetryService()
