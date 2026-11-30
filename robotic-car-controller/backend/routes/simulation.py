from flask import Blueprint, jsonify, request
from services.simulation_service import simulation_service
from utils.exceptions import ValidationError, SimulationLockedError
from utils.validators import (
    validate_arm_command,
    validate_car_command,
    validate_joystick_command,
)

simulation_bp = Blueprint("simulation", __name__, url_prefix="/api/simulation")
control_compat_bp = Blueprint("control_compat", __name__, url_prefix="/api/control")


@simulation_bp.route("/status", methods=["GET"])
def get_simulation_status():
    return jsonify({"success": True, **simulation_service.get_status()}), 200


@simulation_bp.route("/control", methods=["POST"])
def control_simulation():
    """
    Unified simulation control endpoint.
    Supports target types: 'car', 'joystick', 'arm', 'arm_preset', 'reset'.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Payload must be a JSON object")

    target = data.get("type")
    if not target:
        if "direction" in data:
            target = "car"
        elif "x" in data and "y" in data:
            target = "joystick"
        elif "preset" in data:
            target = "arm_preset"
        elif any(k in data for k in ("base", "shoulder", "elbow", "gripper")):
            target = "arm"
        else:
            raise ValidationError(
                "Missing 'type' ('car', 'joystick', 'arm', 'arm_preset', 'reset') or valid control fields"
            )

    if target == "reset":
        state = simulation_service.reset_all()
        return jsonify({"success": True, "action": "reset", "state": state}), 200

    status = simulation_service.get_status()
    if status["car"]["emergency_stop"] and target in ("car", "joystick", "arm", "arm_preset"):
        raise SimulationLockedError("Cannot execute control command while emergency stop is active")

    if target == "car":
        valid, err = validate_car_command(data)
        if not valid:
            raise ValidationError(err)
        state = simulation_service.move_car(data["direction"], data.get("speed", 150))
        return jsonify({"success": True, "type": "car", "state": state}), 200

    if target == "joystick":
        valid, err = validate_joystick_command(data)
        if not valid:
            raise ValidationError(err)
        state = simulation_service.move_joystick(float(data["x"]), float(data["y"]))
        return jsonify({"success": True, "type": "joystick", "state": state}), 200

    if target == "arm":
        valid, err = validate_arm_command(data)
        if not valid:
            raise ValidationError(err)
        state = simulation_service.move_arm(
            base=data.get("base"),
            shoulder=data.get("shoulder"),
            elbow=data.get("elbow"),
            gripper=data.get("gripper"),
        )
        return jsonify({"success": True, "type": "arm", "state": state}), 200

    if target == "arm_preset":
        preset = data.get("preset")
        state = simulation_service.apply_arm_preset(preset)
        if state is None:
            raise ValidationError(
                f"Invalid preset '{preset}'. Choose from {simulation_service.get_available_presets()}"
            )
        return jsonify({"success": True, "type": "arm_preset", "preset": preset, "state": state}), 200

    raise ValidationError(f"Unsupported simulation control type '{target}'")


@simulation_bp.route("/stop", methods=["POST"])
def stop_simulation():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        raise ValidationError("Payload must be a JSON object")

    action = data.get("action", "trigger")
    if action not in ("trigger", "reset"):
        raise ValidationError("Action must be 'trigger' or 'reset'")

    if action == "reset":
        car_state = simulation_service.reset_emergency_stop()
        message = "Emergency stop cleared."
    else:
        car_state = simulation_service.emergency_stop()
        message = "EMERGENCY STOP ENGAGED."

    return jsonify({
        "success": True,
        "message": message,
        "emergency_stop": car_state["emergency_stop"],
        "car_state": car_state,
    }), 200


# --- Backward-compatible /api/control/* endpoints for existing frontend ---

@control_compat_bp.route("/car", methods=["POST"])
def compat_car():
    data = request.get_json(silent=True)
    valid, err = validate_car_command(data)
    if not valid:
        raise ValidationError(err)
    state = simulation_service.move_car(data["direction"], data.get("speed", 150))
    return jsonify({"success": True, "state": state}), 200


@control_compat_bp.route("/joystick", methods=["POST"])
def compat_joystick():
    data = request.get_json(silent=True)
    valid, err = validate_joystick_command(data)
    if not valid:
        raise ValidationError(err)
    state = simulation_service.move_joystick(float(data.get("x", 0.0)), float(data.get("y", 0.0)))
    return jsonify({"success": True, "state": state}), 200


@control_compat_bp.route("/arm", methods=["POST"])
def compat_arm():
    data = request.get_json(silent=True)
    valid, err = validate_arm_command(data)
    if not valid:
        raise ValidationError(err)
    state = simulation_service.move_arm(
        base=data.get("base"),
        shoulder=data.get("shoulder"),
        elbow=data.get("elbow"),
        gripper=data.get("gripper"),
    )
    return jsonify({"success": True, "state": state}), 200


@control_compat_bp.route("/arm/preset", methods=["POST"])
def compat_arm_preset():
    data = request.get_json(silent=True) or {}
    preset = data.get("preset")
    state = simulation_service.apply_arm_preset(preset)
    if state is None:
        raise ValidationError(
            f"Invalid preset. Choose from {simulation_service.get_available_presets()}"
        )
    return jsonify({"success": True, "preset": preset, "state": state}), 200


@control_compat_bp.route("/emergency-stop", methods=["POST"])
def compat_emergency_stop():
    return stop_simulation()


@control_compat_bp.route("/state", methods=["GET"])
def compat_state():
    return get_simulation_status()
