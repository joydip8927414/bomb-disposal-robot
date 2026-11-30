import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  timeout: 6000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const robotApi = {
  // Health & System
  getHealth: () => apiClient.get('/health'),
  getSystemStatus: () => apiClient.get('/system/status'),

  // Simulation Control
  getSimulationStatus: () => apiClient.get('/simulation/status'),
  controlSimulation: (payload) => apiClient.post('/simulation/control', payload),
  stopSimulation: (action = 'trigger') => apiClient.post('/simulation/stop', { action }),

  sendCarCommand: (direction, speed = 150) =>
    apiClient.post('/simulation/control', { type: 'car', direction, speed }),

  sendJoystick: (x, y) =>
    apiClient.post('/simulation/control', { type: 'joystick', x, y }),

  sendArmCommand: (joints) =>
    apiClient.post('/simulation/control', { type: 'arm', ...joints }),

  sendArmPreset: (preset) =>
    apiClient.post('/simulation/control', { type: 'arm_preset', preset }),

  triggerEmergencyStop: (action = 'trigger') =>
    apiClient.post('/simulation/stop', { action }),

  getControlState: () => apiClient.get('/simulation/status'),

  // Telemetry
  getTelemetry: () => apiClient.get('/telemetry'),
  getTelemetryCurrent: () => apiClient.get('/telemetry/current'),
  getTelemetryHistory: () => apiClient.get('/telemetry/history'),

  // Camera & YOLO26 Detection
  getCameraStatus: () => apiClient.get('/camera/status'),
  startCamera: () => apiClient.post('/camera/start'),
  stopCamera: () => apiClient.post('/camera/stop'),
  getCameraDetections: () => apiClient.get('/camera/detections'),
  getCameraMetrics: () => apiClient.get('/camera/metrics'),
  getDemoDatasetStatus: () => apiClient.get('/camera/dataset/status'),
  setModelMode: (modelMode) => apiClient.post('/camera/model-mode', { model_mode: modelMode }),
  reconnectCamera: (streamUrl) =>
    apiClient.post('/camera/reconnect', streamUrl ? { stream_url: streamUrl } : {}),
  updateCameraSettings: (settings) => apiClient.post('/camera/settings', settings),
  resetCameraSettings: () => apiClient.post('/camera/settings/reset'),
  getSnapshotUrl: (processed = true) =>
    `${API_BASE_URL}/api/camera/snapshot?processed=${processed}&t=${Date.now()}`,
  getStreamUrl: (cacheBust = 0) =>
    `${API_BASE_URL}/api/camera/stream${cacheBust ? `?t=${cacheBust}` : ''}`,
  getProcessedStreamUrl: (cacheBust = 0) =>
    `${API_BASE_URL}/api/camera/processed-stream${cacheBust ? `?t=${cacheBust}` : ''}`,

  // Logs
  getLogs: (params) => apiClient.get('/logs', { params }),
  addLog: (level, category, message, details) =>
    apiClient.post('/logs', { level, category, message, details }),
  clearLogs: () => apiClient.delete('/logs'),
};

export default apiClient;
