import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { createSocket, setActiveSocketInstance } from '../services/socket';
import { robotApi } from '../services/api';
import {
  captureBackendUrlFromQuery,
  getBackendBaseUrl,
  getBackendOverrideUrl,
  getBackendToken,
  setBackendToken,
  clearBackendToken,
  getDefaultBackendUrl,
  setBackendOverrideUrl,
  clearBackendOverrideUrl,
} from '../services/backendConfig';

const RobotContext = createContext(null);

const THEME_STORAGE_KEY = 'rover-theme';
const DEFAULT_ZOOM_STORAGE_KEY = 'rover-default-zoom';
const ZOOM_LEVELS = [50, 75, 100, 125, 150, 200];

function resolveSystemTheme() {
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  return 'light';
}

export const RobotProvider = ({ children }) => {
  const [activeTab, setActiveTab] = useState('dashboard');

  // Theme State: 'light' | 'dark' | 'system'
  const [themePreference, setThemePreference] = useState(() => {
    try {
      const saved = localStorage.getItem(THEME_STORAGE_KEY);
      return saved === 'light' || saved === 'dark' || saved === 'system' ? saved : 'system';
    } catch {
      return 'system';
    }
  });
  const [resolvedTheme, setResolvedTheme] = useState(() => {
    if (themePreference === 'system') return resolveSystemTheme();
    return themePreference;
  });

  // Preview Zoom State (100% default, persisted preference)
  const [defaultZoom, setDefaultZoom] = useState(() => {
    try {
      const saved = Number(localStorage.getItem(DEFAULT_ZOOM_STORAGE_KEY));
      return ZOOM_LEVELS.includes(saved) ? saved : 100;
    } catch {
      return 100;
    }
  });
  const [previewZoom, setPreviewZoom] = useState(defaultZoom);

  // Backend / Tunnel URL & Optional Session Access Token State
  const [backendUrl, setBackendUrl] = useState(() => {
    captureBackendUrlFromQuery();
    return getBackendBaseUrl();
  });
  const [backendToken, setBackendTokenState] = useState(() => getBackendToken());
  const [backendOverrideUrl, setBackendOverrideState] = useState(() => getBackendOverrideUrl());
  const defaultBackendUrl = getDefaultBackendUrl();
  const socketRef = useRef(null);

  // Connection State
  const [socketConnected, setSocketConnected] = useState(false);
  const [serverOnline, setServerOnline] = useState(false);
  const [demoMode, setDemoMode] = useState(false);
  const [readOnlyMode, setReadOnlyMode] = useState(false);
  const [authRequired, setAuthRequired] = useState(false);

  // Simulation & Safety State
  const [emergencyStop, setEmergencyStop] = useState(false);
  const [speed, setSpeed] = useState(160);

  // Telemetry State (Simulated motion/arm/battery vs measured camera/vision)
  const [telemetry, setTelemetry] = useState({
    timestamp: '--:--:--',
    battery: { percentage: 0, voltage: 0, cell_count: 3, status: 'UNKNOWN', simulated: true },
    power: { current_draw_a: 0, power_w: 0, simulated: true },
    connectivity: { wifi_status: 'DISCONNECTED', camera_connected: false, fps: 0 },
    motion: {
      direction: 'stop',
      speed: 0,
      wheel_rpms: { FL: 0, FR: 0, RL: 0, RR: 0 },
      linear_speed_cms: 0,
      heading: 0,
      emergency_stop: false,
      simulated: true,
    },
    arm: {
      joints: { base: 90, shoulder: 60, elbow: 90, gripper: 30 },
      end_effector: { x: 0, y: 18.2, z: 12.5, reach_cm: 18.2 },
      gripper_state: 'CLOSED',
      simulated: true,
    },
    thermal: { mcu_temp_c: 0, motor_driver_temp_c: 0, simulated: true },
    simulated: true,
  });

  // Real Camera & YOLO26n Vision State
  const [cameraEnabled, setCameraEnabled] = useState(true);
  const [cameraConnected, setCameraConnected] = useState(false);
  const [cameraState, setCameraState] = useState('CONNECTING');
  const [cameraError, setCameraError] = useState(null);
  const [cameraStreamUrl, setCameraStreamUrl] = useState('');
  const [lastFrameTimestamp, setLastFrameTimestamp] = useState(null);
  const [targetResolution, setTargetResolution] = useState('VGA');
  const [jpegQuality, setJpegQuality] = useState(75);
  const [autoReconnect, setAutoReconnect] = useState(true);
  const [visionMode, setVisionMode] = useState('ai'); // 'ai' | 'raw'
  const [streamReloadKey, setStreamReloadKey] = useState(1);

  const [cameraMetrics, setCameraMetrics] = useState({
    camera_enabled: true,
    camera_connected: false,
    inference_active: false,
    camera_fps: 0,
    inference_fps: 0,
    inference_latency_ms: 0,
    resolution: null,
    raw_resolution: null,
    processed_resolution: null,
    model_name: 'yolo26n.pt',
    model_mode: 'pretrained',
    model_loaded: false,
    custom_model_loaded: false,
    total_supported_classes: 80,
    device: 'cpu',
    cuda_available: false,
    inference_size: 320,
    confidence_threshold: 0.5,
    detected_count: 0,
    classes_detected: 0,
  });

  const [detections, setDetections] = useState([]);
  const [classSummary, setClassSummary] = useState([]);
  const [simulatedDemoAlerts, setSimulatedDemoAlerts] = useState([]);
  const [datasetStatus, setDatasetStatus] = useState(null);
  const [logs, setLogs] = useState([]);

  // Apply and persist theme preference + listen to OS system theme changes
  useEffect(() => {
    try {
      localStorage.setItem(THEME_STORAGE_KEY, themePreference);
    } catch {}

    const applyResolved = () => {
      const next = themePreference === 'system' ? resolveSystemTheme() : themePreference;
      setResolvedTheme(next);
      document.documentElement.setAttribute('data-theme', next);
    };

    applyResolved();

    if (themePreference === 'system' && window.matchMedia) {
      const mq = window.matchMedia('(prefers-color-scheme: dark)');
      const handler = () => applyResolved();
      mq.addEventListener('change', handler);
      return () => mq.removeEventListener('change', handler);
    }
  }, [themePreference]);

  const updateDefaultZoom = (val) => {
    const next = ZOOM_LEVELS.includes(Number(val)) ? Number(val) : 100;
    setDefaultZoom(next);
    setPreviewZoom(next);
    try {
      localStorage.setItem(DEFAULT_ZOOM_STORAGE_KEY, String(next));
    } catch {}
  };

  const applyCameraStatus = useCallback((cam) => {
    if (!cam) return;
    if (cam.enabled !== undefined) setCameraEnabled(Boolean(cam.enabled));
    setCameraConnected(Boolean(cam.connected));
    setCameraState(cam.connection_state || (cam.enabled === false ? 'DISABLED' : 'DISCONNECTED'));
    setCameraError(cam.last_error || null);
    if (cam.stream_url) setCameraStreamUrl(cam.stream_url);
    setLastFrameTimestamp(cam.last_frame_timestamp || null);
    if (cam.target_resolution) setTargetResolution(cam.target_resolution);
    if (cam.jpeg_quality !== undefined) setJpegQuality(cam.jpeg_quality);
    if (cam.auto_reconnect !== undefined) setAutoReconnect(Boolean(cam.auto_reconnect));
  }, []);

  const refreshCameraAndHealth = useCallback(async () => {
    try {
      const [healthRes, camRes, metricsRes, detRes, dsRes] = await Promise.all([
        robotApi.getHealth(),
        robotApi.getCameraStatus().catch(() => null),
        robotApi.getCameraMetrics().catch(() => null),
        robotApi.getCameraDetections().catch(() => null),
        robotApi.getDemoDatasetStatus().catch(() => null),
      ]);

      if (healthRes.data?.status === 'healthy') {
        setServerOnline(true);
        setAuthRequired(false);
        setDemoMode(Boolean(healthRes.data?.demo_mode));
        setReadOnlyMode(Boolean(healthRes.data?.read_only));
      }
      if (camRes?.data?.success) {
        applyCameraStatus(camRes.data);
      }
      if (metricsRes?.data?.success) {
        setCameraMetrics(metricsRes.data);
      }
      if (detRes?.data?.success) {
        setDetections(detRes.data.detections || []);
        setClassSummary(detRes.data.class_summary || []);
        setSimulatedDemoAlerts(detRes.data.simulated_demo_alerts || []);
      }
      if (dsRes?.data?.success) {
        setDatasetStatus(dsRes.data);
      }
    } catch (err) {
      setServerOnline(false);
      setCameraConnected(false);
      setCameraState('DISCONNECTED');
      setDemoMode(false);
      setReadOnlyMode(false);
      setAuthRequired(err?.response?.status === 401);
    }
  }, [applyCameraStatus]);

  const fetchLogs = useCallback(async () => {
    try {
      const res = await robotApi.getLogs({ limit: 40 });
      if (res.data?.success) {
        setLogs(res.data.logs);
      }
    } catch (e) {
      console.warn('Could not fetch logs', e);
    }
  }, []);

  useEffect(() => {
    refreshCameraAndHealth();
    fetchLogs();
    const healthInterval = setInterval(refreshCameraAndHealth, 4000);

    const activeSocket = createSocket(backendUrl, backendToken);
    socketRef.current = activeSocket;
    setActiveSocketInstance(activeSocket);

    activeSocket.on('connect', () => {
      setSocketConnected(true);
      setServerOnline(true);
    });

    activeSocket.on('disconnect', () => {
      setSocketConnected(false);
    });

    activeSocket.on('telemetry_update', (data) => {
      if (data) {
        setTelemetry(data);
        if (data.motion?.emergency_stop !== undefined) {
          setEmergencyStop(data.motion.emergency_stop);
        }
      }
    });

    activeSocket.on('camera_status_update', (cam) => {
      applyCameraStatus(cam);
    });

    activeSocket.on('camera_metrics_update', (metrics) => {
      if (metrics) {
        setCameraMetrics(metrics);
      }
    });

    activeSocket.on('camera_detections_update', (payload) => {
      if (payload) {
        setDetections(payload.detections || []);
        setClassSummary(payload.class_summary || []);
        setSimulatedDemoAlerts(payload.simulated_demo_alerts || []);
      }
    });

    activeSocket.on('car_state_update', (carState) => {
      if (carState) {
        setTelemetry((prev) => ({
          ...prev,
          motion: { ...prev.motion, ...carState },
        }));
        if (carState.emergency_stop !== undefined) {
          setEmergencyStop(carState.emergency_stop);
        }
      }
    });

    activeSocket.on('arm_state_update', (armState) => {
      if (armState) {
        setTelemetry((prev) => ({
          ...prev,
          arm: armState,
        }));
      }
    });

    activeSocket.on('emergency_stop_alert', (alert) => {
      setEmergencyStop(alert.active);
    });

    activeSocket.on('logs_update', (payload) => {
      if (payload?.logs) {
        setLogs(payload.logs);
      }
    });

    return () => {
      clearInterval(healthInterval);
      activeSocket.removeAllListeners();
      activeSocket.disconnect();
    };
  }, [backendUrl, backendToken, refreshCameraAndHealth, fetchLogs, applyCameraStatus]);

  const updateBackendToken = useCallback((nextToken) => {
    const saved = setBackendToken(nextToken);
    setBackendTokenState(saved);
    setSocketConnected(false);
    setServerOnline(false);
    setAuthRequired(false);
    setStreamReloadKey((k) => k + 1);
    return saved;
  }, []);

  const clearStoredBackendToken = useCallback(() => {
    clearBackendToken();
    setBackendTokenState('');
    setSocketConnected(false);
    setServerOnline(false);
    setStreamReloadKey((k) => k + 1);
  }, []);

  const updateBackendUrl = useCallback(
    (nextUrl) => {
      const saved = setBackendOverrideUrl(nextUrl);
      setBackendOverrideState(saved);
      setBackendUrl(saved);
      setSocketConnected(false);
      setServerOnline(false);
      setStreamReloadKey((k) => k + 1);
      return saved;
    },
    []
  );

  const resetBackendUrl = useCallback(() => {
    const fallback = clearBackendOverrideUrl();
    setBackendOverrideState('');
    setBackendUrl(fallback);
    setSocketConnected(false);
    setServerOnline(false);
    setStreamReloadKey((k) => k + 1);
    return fallback;
  }, []);

  const toggleCameraPower = async (nextEnabled) => {
    const target = typeof nextEnabled === 'boolean' ? nextEnabled : !cameraEnabled;
    try {
      const res = target ? await robotApi.startCamera() : await robotApi.stopCamera();
      if (res.data?.success) {
        applyCameraStatus(res.data);
      }
      if (target) {
        setStreamReloadKey((k) => k + 1);
      } else {
        setDetections([]);
        setClassSummary([]);
        setSimulatedDemoAlerts([]);
      }
      setTimeout(refreshCameraAndHealth, 500);
    } catch (err) {
      setCameraError(err.message || 'Failed to change camera power state');
    }
  };

  const reconnectCamera = async () => {
    setCameraEnabled(true);
    setCameraState('CONNECTING');
    setCameraError(null);
    try {
      const res = await robotApi.reconnectCamera();
      if (res.data?.success) {
        applyCameraStatus(res.data);
      }
      setStreamReloadKey((k) => k + 1);
      setTimeout(refreshCameraAndHealth, 800);
    } catch (err) {
      setCameraError(err.message || 'Failed to contact backend camera service');
      setCameraState('DISCONNECTED');
    }
  };

  const changeCameraResolution = async (resolution) => {
    setTargetResolution(resolution);
    try {
      const res = await robotApi.updateCameraSettings({ resolution });
      setStreamReloadKey((k) => k + 1);
      setTimeout(refreshCameraAndHealth, 500);
      return res.data;
    } catch (err) {
      console.error('Failed updating resolution:', err);
      return null;
    }
  };

  const sendCarDirection = async (direction) => {
    try {
      const sock = socketRef.current;
      if (sock?.connected) {
        sock.emit('cmd_car_move', { direction, speed });
      } else {
        await robotApi.sendCarCommand(direction, speed);
      }
    } catch (err) {
      console.error('Failed to move car:', err);
    }
  };

  const sendJoystickMove = (x, y) => {
    try {
      const sock = socketRef.current;
      if (sock?.connected) {
        sock.emit('cmd_joystick', { x, y });
      } else {
        robotApi.sendJoystick(x, y);
      }
    } catch (err) {
      console.error('Joystick error:', err);
    }
  };

  const sendArmJoints = async (joints) => {
    try {
      const sock = socketRef.current;
      if (sock?.connected) {
        sock.emit('cmd_arm_move', joints);
      } else {
        await robotApi.sendArmCommand(joints);
      }
    } catch (err) {
      console.error('Failed to move arm:', err);
    }
  };

  const setArmPreset = async (preset) => {
    try {
      const res = await robotApi.sendArmPreset(preset);
      if (res.data?.success) {
        setTelemetry((prev) => ({ ...prev, arm: res.data.state }));
      }
    } catch (err) {
      console.error('Preset error:', err);
    }
  };

  const toggleEmergencyStop = async () => {
    const nextState = !emergencyStop;
    const sock = socketRef.current;
    try {
      if (nextState) {
        if (sock?.connected) sock.emit('cmd_emergency_stop');
        await robotApi.triggerEmergencyStop('trigger');
        setEmergencyStop(true);
      } else {
        if (sock?.connected) sock.emit('cmd_reset_emergency');
        await robotApi.triggerEmergencyStop('reset');
        setEmergencyStop(false);
      }
    } catch (err) {
      console.error('E-Stop error:', err);
    }
  };

  return (
    <RobotContext.Provider
      value={{
        activeTab,
        setActiveTab,
        themePreference,
        setThemePreference,
        resolvedTheme,
        zoomLevels: ZOOM_LEVELS,
        defaultZoom,
        updateDefaultZoom,
        previewZoom,
        setPreviewZoom,
        backendUrl,
        backendOverrideUrl,
        defaultBackendUrl,
        backendToken,
        updateBackendUrl,
        resetBackendUrl,
        updateBackendToken,
        clearBackendToken: clearStoredBackendToken,
        socketConnected,
        serverOnline,
        demoMode,
        readOnlyMode,
        authRequired,
        emergencyStop,
        speed,
        setSpeed,
        telemetry,
        cameraEnabled,
        cameraConnected,
        cameraState,
        cameraError,
        cameraStreamUrl,
        lastFrameTimestamp,
        targetResolution,
        jpegQuality,
        autoReconnect,
        visionMode,
        setVisionMode,
        streamReloadKey,
        setStreamReloadKey,
        cameraMetrics,
        detections,
        classSummary,
        simulatedDemoAlerts,
        datasetStatus,
        logs,
        fetchLogs,
        toggleCameraPower,
        reconnectCamera,
        changeCameraResolution,
        refreshCameraAndHealth,
        sendCarDirection,
        sendJoystickMove,
        sendArmJoints,
        setArmPreset,
        toggleEmergencyStop,
      }}
    >
      {children}
    </RobotContext.Provider>
  );
};

export const useRobot = () => {
  const context = useContext(RobotContext);
  if (!context) {
    throw new Error('useRobot must be used within a RobotProvider');
  }
  return context;
};
