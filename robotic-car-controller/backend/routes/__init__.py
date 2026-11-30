from routes.health import health_bp
from routes.camera import camera_bp
from routes.telemetry import telemetry_bp
from routes.simulation import simulation_bp, control_compat_bp
from routes.logs import logs_bp


def register_blueprints(app):
    app.register_blueprint(health_bp)
    app.register_blueprint(camera_bp)
    app.register_blueprint(telemetry_bp)
    app.register_blueprint(simulation_bp)
    app.register_blueprint(control_compat_bp)
    app.register_blueprint(logs_bp)
