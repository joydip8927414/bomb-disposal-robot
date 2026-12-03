import React, { useState, useRef, useEffect } from 'react';
import { useRobot } from '../context/RobotContext';
import { robotApi } from '../services/api';
import {
  Camera,
  CameraOff,
  Power,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Maximize2,
  Minimize2,
  RefreshCw,
  Loader2,
  Cpu,
  CircleAlert,
  MousePointer,
} from 'lucide-react';

const CameraFeed = () => {
  const {
    cameraEnabled,
    cameraConnected,
    cameraState,
    cameraError,
    cameraStreamUrl,
    lastFrameTimestamp,
    targetResolution,
    visionMode,
    setVisionMode,
    streamReloadKey,
    setStreamReloadKey,
    zoomLevels,
    defaultZoom,
    previewZoom,
    setPreviewZoom,
    cameraMetrics,
    detections,
    classSummary,
    simulatedDemoAlerts,
    toggleCameraPower,
    reconnectCamera,
    changeCameraResolution,
  } = useRobot();

  const [isFullscreen, setIsFullscreen] = useState(false);
  const [imgLoading, setImgLoading] = useState(false);
  const [imgError, setImgError] = useState(false);
  const [wheelZoomEnabled, setWheelZoomEnabled] = useState(false);

  const containerRef = useRef(null);
  const prevConnectedRef = useRef(cameraConnected);

  useEffect(() => {
    if (!prevConnectedRef.current && cameraConnected && cameraEnabled) {
      setImgError(false);
      setImgLoading(true);
      setStreamReloadKey((k) => k + 1);
    }
    prevConnectedRef.current = cameraConnected;
  }, [cameraConnected, cameraEnabled, setStreamReloadKey]);

  useEffect(() => {
    if (cameraEnabled && cameraConnected) {
      setImgError(false);
      setImgLoading(true);
    } else if (!cameraEnabled) {
      setImgLoading(false);
      setImgError(false);
    }
  }, [visionMode, streamReloadKey, cameraConnected, cameraEnabled]);

  // Auto-recover long-lived MJPEG streams if Cloudflare Tunnel resets the connection (~100-125s)
  useEffect(() => {
    if (!imgError || !cameraConnected || !cameraEnabled) return;
    const retryTimer = setTimeout(() => {
      setImgError(false);
      setImgLoading(true);
      setStreamReloadKey((k) => k + 1);
    }, 1500);
    return () => clearTimeout(retryTimer);
  }, [imgError, cameraConnected, cameraEnabled, setStreamReloadKey]);

  useEffect(() => {
    const onFullscreenChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener('fullscreenchange', onFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', onFullscreenChange);
  }, []);

  const toggleFullscreen = () => {
    if (!containerRef.current) return;
    if (!document.fullscreenElement) {
      containerRef.current.requestFullscreen().catch((err) => console.error(err));
    } else {
      document.exitFullscreen().catch((err) => console.error(err));
    }
  };

  const stepZoom = (delta) => {
    const idx = zoomLevels.indexOf(previewZoom);
    if (idx === -1) {
      setPreviewZoom(100);
      return;
    }
    const nextIdx = Math.max(0, Math.min(zoomLevels.length - 1, idx + delta));
    setPreviewZoom(zoomLevels[nextIdx]);
  };

  const handleWheelZoom = (e) => {
    if (!wheelZoomEnabled) return;
    e.preventDefault();
    if (e.deltaY < 0) {
      stepZoom(1);
    } else if (e.deltaY > 0) {
      stepZoom(-1);
    }
  };

  const streamSrc =
    visionMode === 'ai'
      ? robotApi.getProcessedStreamUrl(streamReloadKey)
      : robotApi.getStreamUrl(streamReloadKey);

  const zoomScale = previewZoom / 100;

  return (
    <div
      ref={containerRef}
      className={`industrial-card flex flex-col overflow-hidden w-full ${
        isFullscreen ? 'w-screen h-screen rounded-none' : ''
      }`}
    >
      {/* Compact Professional Camera Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-[var(--bg-surface)] border-b border-[var(--border-color)]">
        {/* Left: Status Indicator & Camera ON/OFF Toggle */}
        <div className="flex items-center gap-2">
          {!cameraEnabled ? (
            <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-[4px] text-[11px] font-mono font-medium bg-[var(--bg-primary)] text-[var(--text-secondary)] border border-[var(--border-color)]">
              <CameraOff className="w-3.5 h-3.5" strokeWidth={1.75} />
              Disabled
            </span>
          ) : cameraConnected ? (
            <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-[4px] text-[11px] font-mono font-semibold bg-[#B6FF00] text-[#111827]">
              <Camera className="w-3.5 h-3.5" strokeWidth={1.75} />
              Connected
            </span>
          ) : cameraState === 'CONNECTING' || cameraState === 'RECONNECTING' ? (
            <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-[4px] text-[11px] font-mono font-medium bg-[var(--bg-primary)] text-[var(--text-primary)] border border-[var(--border-color)]">
              <Loader2 className="w-3.5 h-3.5 animate-spin" strokeWidth={1.75} />
              {cameraState === 'RECONNECTING' ? 'Reconnecting' : 'Connecting'}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-2 py-1 rounded-[4px] text-[11px] font-mono font-medium bg-[#EF4444]/10 text-[#EF4444] border border-[#EF4444]/30">
              <CameraOff className="w-3.5 h-3.5" strokeWidth={1.75} />
              Disconnected
            </span>
          )}

          {/* Camera ON/OFF Power Toggle */}
          <button
            type="button"
            onClick={() => toggleCameraPower(!cameraEnabled)}
            title={cameraEnabled ? 'Turn Camera Capture OFF' : 'Turn Camera Capture ON'}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[4px] border text-[11px] font-mono font-medium ${
              cameraEnabled
                ? 'bg-[var(--bg-primary)] text-[var(--text-primary)] border-[var(--border-color)] hover:border-[#EF4444] hover:text-[#EF4444]'
                : 'bg-[#B6FF00] text-[#111827] border-[#111827]/20 font-semibold'
            }`}
          >
            <Power className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>{cameraEnabled ? 'Cam ON' : 'Cam OFF'}</span>
          </button>

          {/* RAW / AI Mode Selector */}
          <div className="inline-flex rounded-[4px] border border-[var(--border-color)] bg-[var(--bg-primary)] p-0.5">
            <button
              type="button"
              onClick={() => setVisionMode('raw')}
              className={`px-2 py-0.5 rounded-[3px] text-[11px] font-mono font-medium ${
                visionMode === 'raw'
                  ? 'bg-[var(--bg-surface)] text-[var(--text-primary)] border border-[var(--border-color)]'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
              title="Raw ESP32-CAM stream"
            >
              RAW
            </button>
            <button
              type="button"
              onClick={() => setVisionMode('ai')}
              className={`px-2 py-0.5 rounded-[3px] text-[11px] font-mono font-medium ${
                visionMode === 'ai'
                  ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
              title="YOLO26n object detection stream"
            >
              AI
            </button>
          </div>
        </div>

        {/* Right: Zoom Controls, Resolution Selector, Reconnect, Fullscreen */}
        <div className="flex flex-wrap items-center gap-1.5">
          {/* Preview Zoom Group */}
          <div className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-[4px] border border-[var(--border-color)] bg-[var(--bg-primary)]">
            <button
              type="button"
              onClick={() => stepZoom(-1)}
              disabled={previewZoom <= zoomLevels[0]}
              title="Zoom Out"
              aria-label="Zoom Out"
              className="p-1 rounded text-[var(--text-primary)] hover:bg-[var(--bg-surface)] disabled:opacity-40"
            >
              <ZoomOut className="w-4 h-4" strokeWidth={1.75} />
            </button>

            <span className="font-mono text-[11px] font-medium text-[var(--text-primary)] min-w-[38px] text-center">
              {previewZoom}%
            </span>

            <button
              type="button"
              onClick={() => stepZoom(1)}
              disabled={previewZoom >= zoomLevels[zoomLevels.length - 1]}
              title="Zoom In"
              aria-label="Zoom In"
              className="p-1 rounded text-[var(--text-primary)] hover:bg-[var(--bg-surface)] disabled:opacity-40"
            >
              <ZoomIn className="w-4 h-4" strokeWidth={1.75} />
            </button>

            <input
              type="range"
              min={0}
              max={zoomLevels.length - 1}
              step={1}
              value={Math.max(0, zoomLevels.indexOf(previewZoom))}
              onChange={(e) => setPreviewZoom(zoomLevels[Number(e.target.value)])}
              title="Preview zoom slider"
              className="hidden sm:block w-16 accent-[#111827] cursor-pointer"
            />

            <button
              type="button"
              onClick={() => setPreviewZoom(defaultZoom)}
              title={`Reset Zoom (${defaultZoom}%)`}
              aria-label="Reset Zoom"
              className="p-1 rounded text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-surface)]"
            >
              <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.75} />
            </button>

            <button
              type="button"
              onClick={() => setWheelZoomEnabled((v) => !v)}
              title={wheelZoomEnabled ? 'Mouse-wheel zoom enabled (click to disable)' : 'Enable mouse-wheel zoom on preview'}
              aria-label="Toggle mouse wheel zoom"
              className={`p-1 rounded ${
                wheelZoomEnabled
                  ? 'bg-[#B6FF00] text-[#111827]'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              <MousePointer className="w-3.5 h-3.5" strokeWidth={1.75} />
            </button>
          </div>

          {/* Hardware Resolution Selector */}
          <select
            value={targetResolution}
            onChange={(e) => changeCameraResolution(e.target.value)}
            title="Select ESP32-CAM target resolution"
            className="px-2 py-1 rounded-[4px] border border-[var(--border-color)] bg-[var(--bg-primary)] text-[var(--text-primary)] text-[11px] font-mono focus:outline-none"
          >
            <option value="QVGA">QVGA (320×240)</option>
            <option value="VGA">VGA (640×480)</option>
            <option value="SVGA">SVGA (800×600)</option>
          </select>

          {/* Reconnect */}
          <button
            type="button"
            onClick={reconnectCamera}
            title="Reconnect ESP32-CAM Stream"
            aria-label="Reconnect Camera"
            className="p-1.5 rounded-[4px] border border-[var(--border-color)] bg-[var(--bg-surface)] hover:bg-[var(--bg-primary)] text-[var(--text-primary)]"
          >
            <RefreshCw
              className={`w-4 h-4 ${
                (cameraState === 'CONNECTING' || cameraState === 'RECONNECTING') && cameraEnabled
                  ? 'animate-spin'
                  : ''
              }`}
              strokeWidth={1.75}
            />
          </button>

          {/* Fullscreen */}
          <button
            type="button"
            onClick={toggleFullscreen}
            title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen Preview'}
            aria-label={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen Preview'}
            className="p-1.5 rounded-[4px] border border-[var(--border-color)] bg-[var(--bg-surface)] hover:bg-[var(--bg-primary)] text-[var(--text-primary)]"
          >
            {isFullscreen ? (
              <Minimize2 className="w-4 h-4" strokeWidth={1.75} />
            ) : (
              <Maximize2 className="w-4 h-4" strokeWidth={1.75} />
            )}
          </button>
        </div>
      </div>

      {/* Camera Viewport: 16:9 max 60vh normal mode; full screen fit in fullscreen; zoom only on preview */}
      <div
        onWheel={handleWheelZoom}
        className={`relative w-full bg-[var(--viewport-bg)] flex items-center justify-center overflow-hidden ${
          isFullscreen ? 'flex-1 min-h-0' : 'aspect-video max-h-[60vh]'
        }`}
      >
        {!cameraEnabled ? (
          <div className="flex flex-col items-center justify-center text-center p-6 max-w-sm space-y-3">
            <div className="w-11 h-11 rounded-[6px] bg-[#191B1E] border border-[#303238] flex items-center justify-center">
              <CameraOff className="w-5 h-5 text-[#A1A1AA]" strokeWidth={1.75} />
            </div>
            <div className="space-y-1">
              <div className="text-[15px] font-semibold text-[#F4F4F5]">
                Camera Capture Disabled
              </div>
              <p className="text-[13px] text-[#A1A1AA]">
                Software streaming and YOLO26 inference are paused to save CPU and network bandwidth.
              </p>
            </div>
            <button
              type="button"
              onClick={() => toggleCameraPower(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[6px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] text-xs font-mono font-semibold"
            >
              <Power className="w-4 h-4" strokeWidth={1.75} />
              Turn Camera ON
            </button>
          </div>
        ) : cameraConnected && !imgError ? (
          <>
            {imgLoading && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-[var(--viewport-bg)] text-[#F4F4F5] z-10 gap-2">
                <Loader2 className="w-6 h-6 animate-spin text-[#B6FF00]" strokeWidth={1.75} />
                <span className="text-xs font-mono">Loading live MJPEG stream...</span>
              </div>
            )}
            <img
              key={`${visionMode}-${streamReloadKey}`}
              src={streamSrc}
              alt="ESP32-CAM Live Video Feed"
              className="block"
              style={{
                objectFit: 'contain',
                objectPosition: 'center',
                transform: previewZoom === 100 ? 'none' : `scale(${zoomScale})`,
                transformOrigin: 'center center',
                width: '100%',
                height: '100%',
              }}
              onLoad={() => setImgLoading(false)}
              onError={() => {
                setImgLoading(false);
                setImgError(true);
              }}
            />
          </>
        ) : (
          <div className="flex flex-col items-center justify-center text-center p-6 max-w-md space-y-3">
            {cameraState === 'CONNECTING' || cameraState === 'RECONNECTING' ? (
              <>
                <Loader2 className="w-7 h-7 animate-spin text-[#B6FF00]" strokeWidth={1.75} />
                <div className="text-[15px] font-semibold text-[#F4F4F5]">
                  {cameraState === 'RECONNECTING' ? 'Reconnecting to ESP32-CAM...' : 'Connecting to ESP32-CAM...'}
                </div>
                <div className="text-xs font-mono text-[#A1A1AA] break-all">
                  {cameraStreamUrl || 'Configured CAMERA_URL'}
                </div>
              </>
            ) : (
              <>
                <div className="w-10 h-10 rounded-[6px] bg-[#EF4444]/15 border border-[#EF4444]/40 flex items-center justify-center">
                  <CameraOff className="w-5 h-5 text-[#EF4444]" strokeWidth={1.75} />
                </div>
                <div className="space-y-1">
                  <div className="text-[15px] font-semibold text-[#F4F4F5]">
                    ESP32-CAM Disconnected
                  </div>
                  <p className="text-[13px] text-[#A1A1AA]">
                    Live video is currently unavailable. Verify camera power and Wi-Fi connection.
                  </p>
                </div>
                {cameraError && (
                  <div className="w-full p-2.5 rounded-[4px] bg-[#191B1E] border border-[#303238] text-[11px] font-mono text-[#FCA5A5] break-words">
                    {cameraError}
                  </div>
                )}
                <button
                  type="button"
                  onClick={reconnectCamera}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-[6px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] text-xs font-mono font-semibold"
                >
                  <RefreshCw className="w-4 h-4" strokeWidth={1.75} />
                  Retry Connection
                </button>
              </>
            )}
          </div>
        )}
      </div>

      {/* Simulated Educational Demonstration Alert Banner */}
      {simulatedDemoAlerts.length > 0 && (
        <div className="bg-[#EF4444]/10 border-t border-[#EF4444] px-4 py-2 flex items-center gap-2 text-xs font-mono text-[#EF4444]">
          <CircleAlert className="w-4 h-4 shrink-0" strokeWidth={1.75} />
          <span className="font-semibold">{simulatedDemoAlerts[0].message}</span>
        </div>
      )}

      {/* Actual Performance Metrics Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-px bg-[var(--border-color)] border-t border-[var(--border-color)] text-xs">
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Camera FPS</span>
          <span className="font-mono font-medium text-[15px] text-[var(--text-primary)]">{cameraMetrics.camera_fps} fps</span>
        </div>
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Inference FPS</span>
          <span className="font-mono font-medium text-[15px] text-[var(--text-primary)]">{cameraMetrics.inference_fps} fps</span>
        </div>
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Latency</span>
          <span className="font-mono font-medium text-[15px] text-[var(--text-primary)]">{cameraMetrics.inference_latency_ms} ms</span>
        </div>
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Resolution</span>
          <span className="font-mono font-medium text-[15px] text-[var(--text-primary)]">{cameraMetrics.resolution || '--'}</span>
        </div>
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Active Model</span>
          <span
            className={`font-mono font-medium text-[13px] flex items-center gap-1 truncate ${
              cameraMetrics.model_loaded ? 'text-[var(--text-primary)]' : 'text-[#EF4444]'
            }`}
            title={cameraMetrics.model_error || (cameraMetrics.model_loaded ? 'Model loaded' : 'Model unavailable')}
          >
            <Cpu className="w-3.5 h-3.5 shrink-0" strokeWidth={1.75} />
            <span className="truncate">
              {cameraMetrics.model_loaded ? `${cameraMetrics.model_name} (Loaded)` : 'Model Unavailable'}
            </span>
          </span>
        </div>
        <div className="bg-[var(--bg-primary)] px-3 py-2">
          <span className="block text-[11px] font-mono text-[var(--text-secondary)]">Detected</span>
          <span className="font-mono font-medium text-[15px] text-[var(--text-primary)]">
            {cameraMetrics.detected_count} ({cameraMetrics.classes_detected || 0} cls)
          </span>
        </div>
      </div>

      {/* Live Multi-Class Detection Results & Class-Wise Summary Panel */}
      <div className="bg-[var(--bg-surface)] border-t border-[var(--border-color)] px-4 py-3 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-[12px] font-semibold text-[var(--text-primary)]">
            Detected Objects ({cameraMetrics.total_supported_classes || 80} COCO classes)
          </span>
          <span className="text-[11px] font-mono text-[var(--text-secondary)]">
            {!cameraEnabled
              ? 'Inference paused'
              : lastFrameTimestamp
              ? `Last frame: ${new Date(lastFrameTimestamp).toLocaleTimeString()}`
              : 'No frame received'}
          </span>
        </div>

        {!cameraEnabled ? (
          <div className="text-[12px] text-[var(--text-secondary)] font-mono">
            Camera is turned OFF. Turn Camera ON to resume inference.
          </div>
        ) : !cameraConnected ? (
          <div className="text-[12px] text-[var(--text-secondary)] font-mono">
            Waiting for live ESP32-CAM video stream...
          </div>
        ) : detections.length === 0 ? (
          <div className="text-[12px] text-[var(--text-secondary)] font-mono">
            No objects detected above {Math.round((cameraMetrics.confidence_threshold || 0.5) * 100)}% confidence.
          </div>
        ) : (
          <div className="space-y-2">
            {classSummary.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                {classSummary.map((item) => (
                  <span
                    key={item.label}
                    className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] bg-[var(--bg-primary)] border text-[11px] font-mono font-medium text-[var(--text-primary)]"
                    style={{ borderColor: item.color }}
                  >
                    <span
                      className="w-2.5 h-2.5 rounded-[2px] shrink-0"
                      style={{ backgroundColor: item.color }}
                    />
                    <span>{item.label}</span>
                    <span className="text-[var(--text-secondary)]">×{item.count}</span>
                  </span>
                ))}
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              {detections.map((det, idx) => (
                <div
                  key={`${det.label}-${idx}`}
                  className="inline-flex items-center gap-2 px-2.5 py-1 rounded-[4px] bg-[var(--bg-surface)] border text-[12px] font-mono"
                  style={{ borderColor: det.color }}
                >
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: det.color }}
                  />
                  <span className="font-medium text-[var(--text-primary)]">{det.label}</span>
                  <span className="text-[var(--text-secondary)]">{det.confidence_pct}%</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default CameraFeed;
