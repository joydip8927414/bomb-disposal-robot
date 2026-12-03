import React, { useState, useEffect } from 'react';
import { useRobot } from '../context/RobotContext';
import { robotApi } from '../services/api';
import { isValidHttpUrl, normalizeBaseUrl } from '../services/backendConfig';
import { X, Settings2, Server, Camera, Sliders, CheckCircle2, CircleAlert } from 'lucide-react';

const SettingsModal = ({ isOpen, onClose }) => {
  const {
    backendUrl,
    backendOverrideUrl,
    backendToken,
    readOnlyMode,
    updateBackendUrl,
    resetBackendUrl,
    updateBackendToken,
    cameraStreamUrl,
    cameraMetrics,
    targetResolution,
    jpegQuality,
    refreshCameraAndHealth,
    setStreamReloadKey,
  } = useRobot();

  const [tunnelUrl, setTunnelUrl] = useState(backendUrl || '');
  const [tokenInput, setTokenInput] = useState(backendToken || '');
  const [streamUrl, setStreamUrl] = useState(cameraStreamUrl || '');
  const [confidence, setConfidence] = useState(cameraMetrics.confidence_threshold || 0.5);
  const [inferenceSize, setInferenceSize] = useState(cameraMetrics.inference_size || 320);
  const [resolution, setResolution] = useState(targetResolution || 'VGA');
  const [quality, setQuality] = useState(jpegQuality || 75);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  useEffect(() => {
    if (backendUrl) setTunnelUrl(backendUrl);
  }, [backendUrl]);

  useEffect(() => {
    setTokenInput(backendToken || '');
  }, [backendToken]);

  useEffect(() => {
    if (cameraStreamUrl) setStreamUrl(cameraStreamUrl);
  }, [cameraStreamUrl]);

  useEffect(() => {
    if (targetResolution) setResolution(targetResolution);
  }, [targetResolution]);

  useEffect(() => {
    if (jpegQuality) setQuality(jpegQuality);
  }, [jpegQuality]);

  if (!isOpen) return null;

  const handleSave = async (e) => {
    e.preventDefault();
    setErrorMsg(null);
    const cleanedBackend = normalizeBaseUrl(tunnelUrl);
    const cleanedToken = tokenInput.trim();
    if (cleanedBackend && !isValidHttpUrl(cleanedBackend)) {
      setErrorMsg('Backend / Tunnel URL must start with http:// or https://');
      return;
    }

    const endpointChanged =
      (cleanedBackend && cleanedBackend !== backendUrl) || cleanedToken !== (backendToken || '');
    if (cleanedToken !== (backendToken || '')) {
      updateBackendToken(cleanedToken);
    }
    if (cleanedBackend && cleanedBackend !== backendUrl) {
      updateBackendUrl(cleanedBackend);
    }

    if (readOnlyMode && endpointChanged) {
      setStreamReloadKey((k) => k + 1);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
      return;
    }

    try {
      await robotApi.updateCameraSettings({
        stream_url: streamUrl,
        confidence: Number(confidence),
        inference_size: Number(inferenceSize),
        resolution,
        jpeg_quality: Number(quality),
      });
      setStreamReloadKey((k) => k + 1);
      refreshCameraAndHealth();
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
    } catch (err) {
      if (endpointChanged) {
        setSavedSuccess(true);
        setTimeout(() => setSavedSuccess(false), 2000);
      } else {
        setErrorMsg(err.response?.data?.error || 'Backend unreachable; verify tunnel URL or read-only demo limits.');
      }
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#101113]/65">
      <div className="industrial-card w-full max-w-lg p-6 space-y-5">
        <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-3">
          <div className="flex items-center gap-2 text-[var(--text-primary)]">
            <Settings2 className="w-5 h-5" strokeWidth={1.75} />
            <h3 className="font-semibold text-[16px]">Quick Camera &amp; Vision Settings</h3>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-primary)]"
            title="Close"
          >
            <X className="w-5 h-5" strokeWidth={1.75} />
          </button>
        </div>

        <form onSubmit={handleSave} className="space-y-4 text-xs">
          <div className="space-y-1">
            <div className="flex items-center justify-between">
              <label className="text-[var(--text-primary)] flex items-center gap-1.5 font-medium">
                <Server className="w-3.5 h-3.5" strokeWidth={1.75} />
                Backend API / Tunnel URL
              </label>
              {backendOverrideUrl && (
                <button
                  type="button"
                  onClick={() => setTunnelUrl(resetBackendUrl())}
                  className="text-[11px] font-mono text-[var(--text-secondary)] hover:text-[var(--text-primary)] underline"
                >
                  Reset Default
                </button>
              )}
            </div>
            <input
              type="text"
              value={tunnelUrl}
              onChange={(e) => setTunnelUrl(e.target.value)}
              placeholder="https://example.trycloudflare.com"
              className="w-full px-3 py-2 rounded-[4px] bg-[var(--bg-surface)] border border-[var(--border-color)] text-[var(--text-primary)] font-mono focus:outline-none focus:border-[var(--text-secondary)]"
            />
          </div>

          <div className="space-y-1">
            <label className="text-[var(--text-primary)] font-medium block">
              Demo Access Token (Optional — Session Only)
            </label>
            <input
              type="password"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="Leave blank for local backend; paste token for online demo"
              autoComplete="off"
              className="w-full px-3 py-2 rounded-[4px] bg-[var(--bg-surface)] border border-[var(--border-color)] text-[var(--text-primary)] font-mono focus:outline-none focus:border-[var(--text-secondary)]"
            />
          </div>

          <div className="space-y-1">
            <label className="text-[var(--text-primary)] flex items-center gap-1.5 font-medium">
              <Camera className="w-3.5 h-3.5" strokeWidth={1.75} />
              ESP32-CAM Stream URL
            </label>
            <input
              type="text"
              value={streamUrl}
              onChange={(e) => setStreamUrl(e.target.value)}
              placeholder="http://10.214.228.107:81/stream"
              className="w-full px-3 py-2 rounded-[4px] bg-[var(--bg-surface)] border border-[var(--border-color)] text-[var(--text-primary)] font-mono focus:outline-none focus:border-[var(--text-secondary)]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2 border-t border-[var(--border-color)]">
            <div className="space-y-1">
              <label className="text-[var(--text-primary)] font-medium block">Target Resolution</label>
              <select
                value={resolution}
                onChange={(e) => setResolution(e.target.value)}
                className="w-full px-2.5 py-1.5 rounded-[4px] bg-[var(--bg-surface)] border border-[var(--border-color)] font-mono text-[var(--text-primary)]"
              >
                <option value="QVGA">QVGA (320×240)</option>
                <option value="VGA">VGA (640×480)</option>
                <option value="SVGA">SVGA (800×600)</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="text-[var(--text-primary)] font-medium block">
                JPEG Quality ({quality}%)
              </label>
              <input
                type="range"
                min="20"
                max="95"
                step="5"
                value={quality}
                onChange={(e) => setQuality(Number(e.target.value))}
                className="w-full accent-[#111827] mt-2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2 border-t border-[var(--border-color)]">
            <div className="space-y-1">
              <label className="text-[var(--text-primary)] flex items-center gap-1.5 font-medium">
                <Sliders className="w-3.5 h-3.5" strokeWidth={1.75} />
                Confidence ({Math.round(confidence * 100)}%)
              </label>
              <input
                type="range"
                min="0.2"
                max="0.9"
                step="0.05"
                value={confidence}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="w-full accent-[#111827]"
              />
            </div>

            <div className="space-y-1">
              <label className="text-[var(--text-primary)] font-medium block">Inference Size</label>
              <select
                value={inferenceSize}
                onChange={(e) => setInferenceSize(Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded-[4px] bg-[var(--bg-surface)] border border-[var(--border-color)] font-mono text-[var(--text-primary)]"
              >
                {[160, 224, 320, 416, 480, 640].map((sz) => (
                  <option key={sz} value={sz}>
                    {sz} × {sz} px
                  </option>
                ))}
              </select>
            </div>
          </div>

          {errorMsg && (
            <div className="p-2 rounded-[4px] bg-[#EF4444]/10 border border-[#EF4444]/40 text-[#EF4444] font-mono flex items-center gap-1.5">
              <CircleAlert className="w-4 h-4 shrink-0" strokeWidth={1.75} />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="flex items-center justify-between pt-4 border-t border-[var(--border-color)]">
            {savedSuccess ? (
              <span className="text-[var(--text-primary)] text-xs flex items-center gap-1 font-mono font-semibold">
                <CheckCircle2 className="w-4 h-4" strokeWidth={1.75} /> Settings saved
              </span>
            ) : (
              <span />
            )}
            <div className="flex gap-2">
              <button
                type="button"
                onClick={onClose}
                className="px-3 py-1.5 rounded-[4px] bg-[var(--bg-primary)] text-[var(--text-primary)] border border-[var(--border-color)] text-xs font-medium"
              >
                Close
              </button>
              <button
                type="submit"
                className="px-4 py-1.5 rounded-[4px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] border border-[#111827]/20 text-xs font-semibold"
              >
                Apply Settings
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

export default SettingsModal;
