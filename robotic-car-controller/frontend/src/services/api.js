import axios from 'axios';
import {
  captureBackendUrlFromQuery,
  getBackendBaseUrl,
  getBackendToken,
} from './backendConfig';

captureBackendUrlFromQuery();

const apiClient = axios.create({
  timeout: 6000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  config.baseURL = `${getBackendBaseUrl()}/api`;
  const token = getBackendToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  } else if (config.headers && 'Authorization' in config.headers) {
    delete config.headers.Authorization;
  }
  return config;
});

function withMediaAuth(url) {
  const token = getBackendToken();
  if (!token) return url;
  const sep = url.includes('?') ? '&' : '?';
  return `${url}${sep}token=${encodeURIComponent(token)}`;
}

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
    withMediaAuth(`${getBackendBaseUrl()}/api/camera/snapshot?processed=${processed}&t=${Date.now()}`),
  getStreamUrl: (cacheBust = 0) =>
    withMediaAuth(`${getBackendBaseUrl()}/api/camera/stream${cacheBust ? `?t=${cacheBust}` : ''}`),
  getProcessedStreamUrl: (cacheBust = 0) =>
    withMediaAuth(`${getBackendBaseUrl()}/api/camera/processed-stream${cacheBust ? `?t=${cacheBust}` : ''}`),

  // Logs
  getLogs: (params) => apiClient.get('/logs', { params }),
  addLog: (level, category, message, details) =>
    apiClient.post('/logs', { level, category, message, details }),
  clearLogs: () => apiClient.delete('/logs'),
};

export default apiClient;
