import React, { useState, useEffect } from 'react';
import { useRobot } from '../context/RobotContext';
import { robotApi } from '../services/api';
import { isValidHttpUrl } from '../services/backendConfig';
import {
  Settings2,
  Sun,
  Moon,
  Monitor,
  Camera,
  Cpu,
  Server,
  Power,
  RotateCcw,
  CheckCircle2,
  CircleAlert,
} from 'lucide-react';

const SettingsPage = () => {
  const {
    themePreference,
    setThemePreference,
    resolvedTheme,
    zoomLevels,
    defaultZoom,
    updateDefaultZoom,
    backendUrl,
    backendOverrideUrl,
    defaultBackendUrl,
    backendToken,
    updateBackendUrl,
    resetBackendUrl,
    updateBackendToken,
    clearBackendToken,
    readOnlyMode,
    authRequired,
    cameraEnabled,
    toggleCameraPower,
    cameraConnected,
    cameraState,
    cameraStreamUrl,
    targetResolution,
    jpegQuality,
    autoReconnect,
    cameraMetrics,
    serverOnline,
    socketConnected,
    refreshCameraAndHealth,
    setStreamReloadKey,
  } = useRobot();

  const [tunnelUrlInput, setTunnelUrlInput] = useState(backendUrl || '');
  const [tokenInput, setTokenInput] = useState(backendToken || '');
  const [streamUrl, setStreamUrl] = useState(cameraStreamUrl || '');
  const [resolution, setResolution] = useState(targetResolution || 'VGA');
  const [quality, setQuality] = useState(jpegQuality || 75);
  const [reconnectEnabled, setReconnectEnabled] = useState(autoReconnect);
  const [confidence, setConfidence] = useState(cameraMetrics.confidence_threshold || 0.5);
  const [inferenceSize, setInferenceSize] = useState(cameraMetrics.inference_size || 320);
  const [device, setDevice] = useState(cameraMetrics.device || 'cpu');

  const [statusMsg, setStatusMsg] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  useEffect(() => {
    if (cameraStreamUrl) setStreamUrl(cameraStreamUrl);
  }, [cameraStreamUrl]);

  useEffect(() => {
    if (backendUrl) setTunnelUrlInput(backendUrl);
  }, [backendUrl]);

  useEffect(() => {
    setTokenInput(backendToken || '');
  }, [backendToken]);

  useEffect(() => {
    if (targetResolution) setResolution(targetResolution);
  }, [targetResolution]);

  useEffect(() => {
    if (jpegQuality) setQuality(jpegQuality);
  }, [jpegQuality]);

  useEffect(() => {
    setReconnectEnabled(autoReconnect);
  }, [autoReconnect]);

  useEffect(() => {
    if (cameraMetrics.device) setDevice(cameraMetrics.device);
  }, [cameraMetrics.device]);

  const handleSave = async (e) => {
    e.preventDefault();
    setErrorMsg(null);
    setStatusMsg(null);

    const trimmedUrl = streamUrl.trim();
    if (trimmedUrl && !/^https?:\/\/.+/.test(trimmedUrl)) {
      setErrorMsg('Camera URL must start with http:// or https://');
      return;
    }

    try {
      const res = await robotApi.updateCameraSettings({
        stream_url: trimmedUrl,
        resolution,
        jpeg_quality: Number(quality),
        auto_reconnect: Boolean(reconnectEnabled),
        confidence: Number(confidence),
        inference_size: Number(inferenceSize),
        device,
      });
      setStreamReloadKey((k) => k + 1);
      refreshCameraAndHealth();
      const hwNote = res.data?.hardware_config_result?.hardware_applied
        ? ' (hardware parameters updated)'
        : '';
      setStatusMsg(`Settings validated and applied${hwNote}.`);
      setTimeout(() => setStatusMsg(null), 3500);
    } catch (err) {
      setErrorMsg(err.response?.data?.error || 'Failed to apply settings.');
    }
  };

  const handleApplyBackendUrl = () => {
    setErrorMsg(null);
    setStatusMsg(null);
    const trimmed = tunnelUrlInput.trim();
    if (!isValidHttpUrl(trimmed)) {
      setErrorMsg('Backend / Tunnel URL must be a valid http:// or https:// URL');
      return;
    }
    updateBackendToken(tokenInput);
    const next = updateBackendUrl(trimmed);
    setTunnelUrlInput(next);
    setStatusMsg(`Backend endpoint updated to ${next}. Reconnecting...`);
    setTimeout(() => setStatusMsg(null), 3500);
  };

  const handleClearToken = () => {
    clearBackendToken();
    setTokenInput('');
    setStatusMsg('Session access token cleared.');
    setTimeout(() => setStatusMsg(null), 2500);
  };

  const handleResetBackendUrl = () => {
    setErrorMsg(null);
    setStatusMsg(null);
    const fallback = resetBackendUrl();
    setTunnelUrlInput(fallback);
    setStatusMsg(`Backend endpoint reset to build default (${fallback}).`);
    setTimeout(() => setStatusMsg(null), 3500);
  };

  const handleReset = async () => {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await robotApi.resetCameraSettings();
      const d = res.data;
      setStreamUrl(d.stream_url || '');
      setResolution(d.target_resolution || 'VGA');
      setQuality(d.jpeg_quality || 75);
      setReconnectEnabled(Boolean(d.auto_reconnect));
      setConfidence(d.confidence_threshold || 0.5);
      setInferenceSize(d.inference_size || 320);
      setDevice(d.device || 'cpu');
      updateDefaultZoom(100);
      setThemePreference('system');
      setStreamReloadKey((k) => k + 1);
      refreshCameraAndHealth();
      setStatusMsg('Settings restored to environment defaults.');
      setTimeout(() => setStatusMsg(null), 3500);
    } catch (err) {
      setErrorMsg(err.response?.data?.error || 'Failed resetting settings.');
    }
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div>
        <h2 className="text-[22px] font-semibold text-[var(--text-primary)] flex items-center gap-2 leading-tight">
          <Settings2 className="w-5 h-5" strokeWidth={1.75} />
          System Settings
        </h2>
        <p className="text-[14px] text-[var(--text-secondary)]">
          Manage appearance themes, ESP32-CAM stream configuration, YOLO26 inference parameters, and system status
        </p>
      </div>

      <form onSubmit={handleSave} className="space-y-4">
        {/* 1. Appearance */}
        <section className="industrial-card p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-2.5">
            <h3 className="text-[15px] font-semibold text-[var(--text-primary)]">
              Appearance
            </h3>
            <span className="text-[12px] font-mono text-[var(--text-secondary)]">
              Active: {resolvedTheme}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {[
              { id: 'light', label: 'Light', desc: '#F7F8FA / #FFFFFF', icon: Sun },
              { id: 'dark', label: 'Dark', desc: '#101113 / #191B1E', icon: Moon },
              { id: 'system', label: 'System', desc: 'Follow OS appearance', icon: Monitor },
            ].map(({ id, label, desc, icon: Icon }) => {
              const active = themePreference === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setThemePreference(id)}
                  className={`p-3 rounded-[6px] border text-left flex items-start gap-3 ${
                    active
                      ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/25'
                      : 'bg-[var(--bg-primary)] text-[var(--text-primary)] border-[var(--border-color)] hover:border-[var(--text-secondary)]'
                  }`}
                >
                  <Icon className="w-[18px] h-[18px] shrink-0 mt-0.5" strokeWidth={1.75} />
                  <div>
                    <div className="text-[14px] font-semibold">{label}</div>
                    <div className={`text-[11px] font-mono ${active ? 'text-[#111827]/80' : 'text-[var(--text-secondary)]'}`}>
                      {desc}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* 2. Camera */}
        <section className="industrial-card p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-2.5">
            <h3 className="text-[15px] font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Camera className="w-4 h-4" strokeWidth={1.75} />
              Camera
            </h3>
            <button
              type="button"
              onClick={() => toggleCameraPower(!cameraEnabled)}
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-[4px] border text-xs font-mono font-semibold ${
                cameraEnabled
                  ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20'
                  : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
              }`}
            >
              <Power className="w-3.5 h-3.5" strokeWidth={1.75} />
              {cameraEnabled ? 'Camera ON' : 'Camera OFF'}
            </button>
          </div>

          <div className="space-y-1">
            <label className="text-[13px] font-medium text-[var(--text-primary)] block">
              ESP32-CAM Stream URL
            </label>
            <input
              type="text"
              value={streamUrl}
              onChange={(e) => setStreamUrl(e.target.value)}
              placeholder="http://10.214.228.107:81/stream"
              className="w-full px-3 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-[var(--text-primary)] font-mono text-xs focus:outline-none focus:border-[var(--text-secondary)]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                Default Preview Zoom
              </label>
              <select
                value={defaultZoom}
                onChange={(e) => updateDefaultZoom(Number(e.target.value))}
                className="w-full px-2.5 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)]"
              >
                {zoomLevels.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {lvl}%
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                Supported Resolution
              </label>
              <select
                value={resolution}
                onChange={(e) => setResolution(e.target.value)}
                className="w-full px-2.5 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)]"
              >
                <option value="QVGA">QVGA (320 × 240)</option>
                <option value="VGA">VGA (640 × 480)</option>
                <option value="SVGA">SVGA (800 × 600)</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                JPEG Quality ({quality}%)
              </label>
              <input
                type="range"
                min="20"
                max="95"
                step="5"
                value={quality}
                onChange={(e) => setQuality(Number(e.target.value))}
                className="w-full accent-[#111827] mt-2.5"
              />
            </div>
          </div>

          <div className="flex items-center justify-between p-3 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)]">
            <div>
              <span className="text-[13px] font-medium text-[var(--text-primary)] block">
                Automatic Reconnection
              </span>
              <span className="text-[12px] text-[var(--text-secondary)]">
                Retry ESP32-CAM connection automatically on stream timeout or drop
              </span>
            </div>
            <button
              type="button"
              onClick={() => setReconnectEnabled((v) => !v)}
              className={`px-3 py-1 rounded-[4px] text-xs font-mono font-semibold border ${
                reconnectEnabled
                  ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20'
                  : 'bg-[var(--bg-surface)] text-[var(--text-secondary)] border-[var(--border-color)]'
              }`}
            >
              {reconnectEnabled ? 'Enabled' : 'Disabled'}
            </button>
          </div>
        </section>

        {/* 3. Computer Vision */}
        <section className="industrial-card p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-2.5">
            <h3 className="text-[15px] font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Cpu className="w-4 h-4" strokeWidth={1.75} />
              Computer Vision
            </h3>
            <span className="text-[12px] font-mono text-[var(--text-secondary)]">
              Model: {cameraMetrics.model_name}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                Confidence Threshold ({Math.round(confidence * 100)}%)
              </label>
              <input
                type="range"
                min="0.2"
                max="0.9"
                step="0.05"
                value={confidence}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="w-full accent-[#111827] mt-2.5"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                Inference Resolution
              </label>
              <select
                value={inferenceSize}
                onChange={(e) => setInferenceSize(Number(e.target.value))}
                className="w-full px-2.5 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)]"
              >
                {[160, 224, 320, 416, 480, 640].map((sz) => (
                  <option key={sz} value={sz}>
                    {sz} × {sz} px
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-[13px] font-medium text-[var(--text-primary)] block">
                Compute Device
              </label>
              <select
                value={device}
                onChange={(e) => setDevice(e.target.value)}
                className="w-full px-2.5 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)]"
              >
                <option value="cpu">CPU</option>
                <option value="cuda" disabled={!cameraMetrics.cuda_available}>
                  CUDA GPU {cameraMetrics.cuda_available ? '(Available)' : '(Unavailable)'}
                </option>
              </select>
            </div>
          </div>
        </section>

        {/* 4. System */}
        <section className="industrial-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-color)] pb-2.5">
            <h3 className="text-[15px] font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Server className="w-4 h-4" strokeWidth={1.75} />
              System &amp; Cloudflare Tunnel Endpoint
            </h3>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">
              {backendOverrideUrl ? 'Runtime Override Active' : `Build Default: ${defaultBackendUrl}`}
            </span>
          </div>

          <div className="space-y-1.5">
            <label className="text-[13px] font-medium text-[var(--text-primary)] block">
              Backend API / Cloudflare Tunnel URL
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={tunnelUrlInput}
                onChange={(e) => setTunnelUrlInput(e.target.value)}
                placeholder="https://example.trycloudflare.com or http://localhost:5000"
                className="flex-1 px-3 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--text-secondary)]"
              />
              <button
                type="button"
                onClick={handleApplyBackendUrl}
                className="px-3.5 py-2 rounded-[4px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] border border-[#111827]/20 text-xs font-mono font-semibold shrink-0"
              >
                Connect URL
              </button>
              {backendOverrideUrl && (
                <button
                  type="button"
                  onClick={handleResetBackendUrl}
                  className="px-3 py-2 rounded-[4px] bg-[var(--bg-primary)] hover:border-[var(--text-secondary)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] shrink-0"
                >
                  Use Default
                </button>
              )}
            </div>
            <p className="text-[11px] text-[var(--text-secondary)]">
              Tip: Paste your free <code className="font-mono">*.trycloudflare.com</code> Quick Tunnel URL here (or open <code className="font-mono">?api=https://...</code>) to reconnect without rebuilding.
            </p>
          </div>

          <div className="space-y-1.5">
            <label className="text-[13px] font-medium text-[var(--text-primary)] block">
              Online Demo Access Token (Optional — Session Only)
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="password"
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                placeholder="Paste DEMO_AUTH_TOKEN when connecting to online demo service"
                autoComplete="off"
                className="flex-1 px-3 py-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] font-mono text-xs text-[var(--text-primary)] focus:outline-none focus:border-[var(--text-secondary)]"
              />
              {backendToken && (
                <button
                  type="button"
                  onClick={handleClearToken}
                  className="px-3 py-2 rounded-[4px] bg-[var(--bg-primary)] hover:border-[var(--text-secondary)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] shrink-0"
                >
                  Clear Token
                </button>
              )}
            </div>
            <p className="text-[11px] text-[var(--text-secondary)]">
              {authRequired
                ? 'Authentication required (401): enter the demo token from demo_backend/.env and click Connect URL.'
                : readOnlyMode
                ? 'Connected to Read-Only Online Demonstration Service (persistent settings & hardware disabled).'
                : 'Leave empty for local http://127.0.0.1:5000 backend testing.'}
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
            <div className="p-3 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex items-center justify-between">
              <span className="text-[var(--text-secondary)]">Backend Status</span>
              <span className={`font-semibold ${serverOnline && socketConnected ? 'text-[var(--text-primary)]' : 'text-[#EF4444]'}`}>
                {authRequired
                  ? 'Auth Required (401)'
                  : serverOnline && socketConnected
                  ? readOnlyMode
                    ? 'Connected (Online Demo · Read-Only)'
                    : 'Connected (REST + Socket.IO)'
                  : 'Offline'}
              </span>
            </div>
            <div className="p-3 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex items-center justify-between">
              <span className="text-[var(--text-secondary)]">Camera Status</span>
              <span className={`font-semibold ${cameraConnected ? 'text-[var(--text-primary)]' : 'text-[var(--text-secondary)]'}`}>
                {cameraState}
              </span>
            </div>
          </div>

          {errorMsg && (
            <div className="p-2.5 rounded-[4px] bg-[#EF4444]/10 border border-[#EF4444]/40 text-xs font-mono text-[#EF4444] flex items-center gap-2">
              <CircleAlert className="w-4 h-4 shrink-0" strokeWidth={1.75} />
              <span>{errorMsg}</span>
            </div>
          )}

          {statusMsg && (
            <div className="p-2.5 rounded-[4px] bg-[#B6FF00]/25 border border-[#B6FF00] text-xs font-mono text-[var(--text-primary)] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.75} />
              <span>{statusMsg}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[var(--border-color)]">
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-[6px] bg-[var(--bg-primary)] hover:border-[var(--text-secondary)] border border-[var(--border-color)] text-xs font-mono font-medium text-[var(--text-primary)]"
            >
              <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.75} />
              Reset Settings
            </button>

            <button
              type="submit"
              className="px-5 py-2 rounded-[6px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] border border-[#111827]/20 text-xs font-semibold"
            >
              Save Settings
            </button>
          </div>
        </section>
      </form>
    </div>
  );
};

export default SettingsPage;
