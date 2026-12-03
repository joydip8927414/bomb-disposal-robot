import React from 'react';
import { useRobot } from '../context/RobotContext';
import {
  Wifi,
  WifiOff,
  Camera,
  CameraOff,
  BatteryMedium,
  CircleAlert,
  Settings2,
  Sun,
  Moon,
  Monitor,
} from 'lucide-react';

const Navbar = ({ onOpenSettings }) => {
  const {
    themePreference,
    setThemePreference,
    socketConnected,
    serverOnline,
    demoMode,
    authRequired,
    cameraEnabled,
    cameraConnected,
    cameraMetrics,
    telemetry,
    emergencyStop,
    toggleEmergencyStop,
  } = useRobot();

  const battPct = telemetry.battery?.percentage ?? 0;
  const battVolts = telemetry.battery?.voltage ?? 0;

  return (
    <header className="bg-[var(--bg-surface)] border-b border-[var(--border-color)] sticky top-0 z-40 px-4 py-2.5">
      <div className="flex items-center justify-between gap-3">
        {/* Brand Identity */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex items-center justify-center w-8 h-8 rounded-[6px] bg-[#111827] text-[#B6FF00] font-mono font-semibold text-xs shrink-0">
            RC
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="font-semibold text-[15px] text-[var(--text-primary)] truncate">
                Rover Command Center
              </h1>
              <span
                className={`hidden md:inline-block px-2 py-0.5 text-[11px] font-mono rounded-[4px] border ${
                  !serverOnline
                    ? 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
                    : cameraMetrics.model_loaded
                    ? 'bg-[var(--bg-primary)] text-[var(--text-primary)] border-[var(--border-color)]'
                    : 'bg-[#EF4444]/10 text-[#EF4444] border-[#EF4444]/30'
                }`}
                title={
                  !serverOnline
                    ? 'Waiting for backend'
                    : cameraMetrics.model_loaded
                    ? `${cameraMetrics.model_name} loaded`
                    : cameraMetrics.model_error || 'YOLO26n model unavailable'
                }
              >
                {!serverOnline
                  ? 'YOLO26n'
                  : cameraMetrics.model_loaded
                  ? 'YOLO26n · Loaded'
                  : 'Model Unavailable'}
              </span>
              {demoMode && (
                <span
                  className="hidden sm:inline-block px-2 py-0.5 text-[11px] font-mono font-semibold rounded-[4px] bg-[#B6FF00] text-[#111827]"
                  title="Connected to isolated read-only online demonstration backend (simulation only)"
                >
                  Online Demo
                </span>
              )}
            </div>
            <p className="text-[12px] text-[var(--text-secondary)] hidden sm:block truncate">
              ESP32-CAM Live Vision &amp; Simulated Rover Console
            </p>
          </div>
        </div>

        {/* Status Indicators, Theme Switcher & Controls */}
        <div className="flex items-center gap-2">
          {/* Simulated Battery */}
          <div
            className="hidden sm:flex items-center gap-1.5 px-2.5 py-1.5 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs"
            title="Simulated 3S LiPo telemetry"
          >
            <BatteryMedium className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
            <span className="font-mono font-medium text-[var(--text-primary)] text-[12px]">
              {battVolts}V · {battPct}%
            </span>
            <span className="text-[10px] font-mono text-[var(--text-secondary)]">SIM</span>
          </div>

          {/* Backend Link Status */}
          <div
            className="hidden lg:flex items-center gap-1.5 px-2.5 py-1.5 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs"
            title={
              authRequired
                ? 'Authentication required — enter Demo Access Token in Settings'
                : socketConnected && serverOnline
                ? demoMode
                  ? 'Online Demonstration Service connected (REST + Socket.IO)'
                  : 'Backend API and Socket.IO connected'
                : 'Backend disconnected'
            }
          >
            {socketConnected && serverOnline ? (
              <>
                <Wifi className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
                <span className="text-[var(--text-primary)] font-mono text-[12px] font-medium">
                  {demoMode ? 'Demo Online' : 'API Online'}
                </span>
              </>
            ) : (
              <>
                <WifiOff className="w-4 h-4 text-[#EF4444]" strokeWidth={1.75} />
                <span className="text-[#EF4444] font-mono text-[12px] font-medium">
                  {authRequired ? 'Auth Required' : 'Offline'}
                </span>
              </>
            )}
          </div>

          {/* Actual Camera Status */}
          <div
            className="hidden md:flex items-center gap-1.5 px-2.5 py-1.5 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs"
            title={
              !cameraEnabled
                ? 'Camera software capture is turned OFF'
                : cameraConnected
                ? 'ESP32-CAM live stream active'
                : 'ESP32-CAM disconnected'
            }
          >
            {!cameraEnabled ? (
              <>
                <CameraOff className="w-4 h-4 text-[var(--text-secondary)]" strokeWidth={1.75} />
                <span className="text-[var(--text-secondary)] text-[12px] font-mono">Cam Off</span>
              </>
            ) : cameraConnected ? (
              <>
                <Camera className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
                <span className="text-[var(--text-primary)] text-[12px] font-mono font-medium">
                  {cameraMetrics.camera_fps} fps
                </span>
              </>
            ) : (
              <>
                <CameraOff className="w-4 h-4 text-[#EF4444]" strokeWidth={1.75} />
                <span className="text-[#EF4444] text-[12px] font-mono font-medium">No Signal</span>
              </>
            )}
          </div>

          {/* Theme Switcher: Light / Dark / System */}
          <div
            className="inline-flex items-center rounded-[6px] border border-[var(--border-color)] bg-[var(--bg-primary)] p-0.5"
            role="group"
            aria-label="Theme selector"
          >
            {[
              { id: 'light', icon: Sun, label: 'Light theme' },
              { id: 'dark', icon: Moon, label: 'Dark theme' },
              { id: 'system', icon: Monitor, label: 'System theme' },
            ].map(({ id, icon: Icon, label }) => {
              const active = themePreference === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setThemePreference(id)}
                  title={label}
                  aria-label={label}
                  className={`p-1.5 rounded-[4px] ${
                    active
                      ? 'bg-[#B6FF00] text-[#111827]'
                      : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  <Icon className="w-4 h-4" strokeWidth={1.75} />
                </button>
              );
            })}
          </div>

          {/* Emergency Stop */}
          <button
            onClick={toggleEmergencyStop}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-[6px] font-mono font-semibold text-xs border ${
              emergencyStop
                ? 'bg-[#EF4444] text-[#FFFFFF] border-[#EF4444]'
                : 'bg-[var(--bg-surface)] text-[#EF4444] hover:bg-[#EF4444] hover:text-[#FFFFFF] border-[#EF4444]'
            }`}
            title="Simulation Emergency Stop"
          >
            <CircleAlert className="w-4 h-4" strokeWidth={1.75} />
            <span className="hidden xs:inline">{emergencyStop ? 'E-Stop Locked' : 'E-Stop'}</span>
          </button>

          {/* Settings Trigger */}
          <button
            onClick={onOpenSettings}
            className="p-2 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--text-secondary)]"
            title="Open Quick Settings"
            aria-label="Open Quick Settings"
          >
            <Settings2 className="w-4 h-4" strokeWidth={1.75} />
          </button>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
