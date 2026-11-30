# Robotics Command Center — System Architecture

## 1. High-Level System Architecture

The Robotics Command Center is engineered as a decoupled, full-stack cyber-physical demonstration system. It separates the high-level human-machine interface (HMI) and computer vision from low-level embedded hardware actuation.

```
┌─────────────────────────────────────────────────────────────┐
│                 React.js + Vite Frontend                    │
│   (Tailwind CSS, Lucide Icons, Recharts, Virtual Joystick)  │
│                   Port 5173 (Browser UI)                    │
└───────────────▲─────────────────────────────▲───────────────┘
                │                             │
    HTTP / REST │                             │ WebSocket
    (Axios API) │                             │ (Socket.IO)
                │                             │
┌───────────────▼─────────────────────────────▼───────────────┐
│                 Python Flask Backend Server                 │
│              (Flask-SocketIO, OpenCV, SQLite)               │
│                   Port 5000 (Localhost)                     │
└───────────────┬─────────────────────────────┬───────────────┘
                │                             │
      MJPEG / OpenCV Feed                     │ Mathematical Simulation
                │                             │ (Safe Physical Decoupling)
┌───────────────▼───────────────┐ ┌───────────▼───────────────┐
│    AI-Thinker ESP32-CAM       │ │ 4-Wheel Mecanum Simulator │
│  (OV2640 Lens, WiFi AP Host)  │ │   & 3-DOF Arm Kinematics  │
│   IP: http://192.168.4.1      │ │     (0 Actuator Hazard)   │
└───────────────────────────────┘ └───────────────────────────┘
```

## 2. Component Decomposition

### A. Frontend Layer (React 18 + Vite)
- **`RobotContext`**: Central reactive state store managing WebSocket links, telemetry caches, safety flags, and UI theme.
- **`CameraFeed`**: Embedded MJPEG stream viewport with hardware-accelerated OpenCV bounding boxes and crosshair reticle.
- **`MovementControl` & `VirtualJoystick`**: Dual input modes generating normalized velocity vectors for omnidirectional Mecanum kinematics.
- **`RoboticArmControl`**: 3-DOF joint angle controllers (Base, Shoulder, Elbow, Gripper) with Denavit-Hartenberg forward kinematics readouts.
- **`TelemetryCharts`**: Real-time multi-metric visualization (Voltage, Current, RPMs, Temperatures).
- **`SystemLogs`**: Live event stream with severity badges and SQLite synchronization.

### B. Backend Layer (Python Flask-SocketIO)
- **`CarSimulator`**: Simulates 4 independent Mecanum wheels ($V_{FL}, V_{FR}, V_{RL}, V_{RR}$), odometry drift, and dead-man switch logic.
- **`RoboticArmSimulator`**: Computes 3D Cartesian coordinates $(X, Y, Z)$ using link trigonometric decomposition.
- **`OpenCVService`**: Real-time HSV color segmentation, morphology filters, and contour bounding for harmless objects (markers, cups, cubes).
- **`CameraService`**: Intercepts ESP32-CAM stream or switches to a synthetic POV rendering bench when hardware is absent.
- **`DbService`**: Persistent SQLite audit trail for all telemetry and control events.

## 3. Safety Architecture
- **Actuator Decoupling**: All drive commands are consumed strictly within the mathematical simulation layer.
- **Hardware E-Stop Lock**: Immediate state cutoff dropping all motor RPMs to 0 and locking arm servos within 5 ms.
