import React, { useState } from 'react';
import CameraFeed from '../components/CameraFeed';
import { useRobot } from '../context/RobotContext';
import { robotApi } from '../services/api';
import { Camera, Download, Cpu, Sliders, FolderCheck, CircleAlert } from 'lucide-react';

const CameraPage = () => {
  const {
    cameraEnabled,
    cameraConnected,
    cameraMetrics,
    detections,
    classSummary,
    datasetStatus,
    visionMode,
    setVisionMode,
    refreshCameraAndHealth,
  } = useRobot();

  const [snapshotTaken, setSnapshotTaken] = useState(false);
  const [confidence, setConfidence] = useState(cameraMetrics.confidence_threshold || 0.5);
  const [modeError, setModeError] = useState(null);

  const takeSnapshot = () => {
    if (!cameraEnabled || !cameraConnected) return;
    const url = robotApi.getSnapshotUrl(visionMode === 'ai');
    const link = document.createElement('a');
    link.href = url;
    link.download = `esp32_cam_frame_${Date.now()}.jpg`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setSnapshotTaken(true);
    setTimeout(() => setSnapshotTaken(false), 2000);
  };

  const applyConfidence = async (val) => {
    const num = Number(val);
    setConfidence(num);
    try {
      await robotApi.updateCameraSettings({ confidence: num });
      refreshCameraAndHealth();
    } catch (err) {
      console.error(err);
    }
  };

  const switchModelMode = async (mode) => {
    setModeError(null);
    try {
      await robotApi.setModelMode(mode);
      refreshCameraAndHealth();
    } catch (err) {
      setModeError(err.response?.data?.error || 'Custom demonstration model is not available.');
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[22px] font-semibold text-[var(--text-primary)] flex items-center gap-2 leading-tight">
            <Camera className="w-5 h-5" strokeWidth={1.75} />
            Live Camera &amp; YOLO26 Vision
          </h2>
          <p className="text-[14px] text-[var(--text-secondary)]">
            Real-time ESP32-CAM MJPEG stream with {cameraMetrics.model_name} ({cameraMetrics.total_supported_classes || 80} COCO classes)
          </p>
        </div>

        <button
          onClick={takeSnapshot}
          disabled={!cameraEnabled || !cameraConnected}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-[6px] text-xs font-mono font-medium border ${
            cameraEnabled && cameraConnected
              ? 'bg-[#B6FF00] text-[#111827] border-[#B6FF00] hover:bg-[#A3E600] font-semibold'
              : 'bg-[var(--bg-surface)] text-[var(--text-secondary)] border-[var(--border-color)] cursor-not-allowed'
          }`}
        >
          <Download className="w-4 h-4" strokeWidth={1.75} />
          <span>{snapshotTaken ? 'Snapshot Saved' : 'Save Snapshot'}</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        <div className="lg:col-span-8">
          <CameraFeed />
        </div>

        <div className="lg:col-span-4 space-y-4">
          {/* Model & Pipeline Settings */}
          <div className="industrial-card p-4 space-y-3">
            <h3 className="font-semibold text-[15px] text-[var(--text-primary)] flex items-center gap-2">
              <Sliders className="w-4 h-4" strokeWidth={1.75} />
              Inference Configuration
            </h3>

            <div className="grid grid-cols-2 gap-2">
              <button
                onClick={() => setVisionMode('raw')}
                className={`py-2 px-3 rounded-[4px] border text-xs font-mono font-medium ${
                  visionMode === 'raw'
                    ? 'bg-[#111827] text-[#FFFFFF] border-[#111827]'
                    : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
                }`}
              >
                Raw Stream
              </button>
              <button
                onClick={() => setVisionMode('ai')}
                className={`py-2 px-3 rounded-[4px] border text-xs font-mono font-semibold ${
                  visionMode === 'ai'
                    ? 'bg-[#B6FF00] text-[#111827] border-[#B6FF00]'
                    : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
                }`}
              >
                YOLO26 AI
              </button>
            </div>

            <div className="space-y-1 pt-2 border-t border-[var(--border-color)]">
              <div className="flex justify-between text-xs font-mono">
                <span className="text-[var(--text-secondary)]">Confidence Threshold</span>
                <span className="font-semibold text-[var(--text-primary)]">{Math.round(confidence * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.2"
                max="0.9"
                step="0.05"
                value={confidence}
                onChange={(e) => applyConfidence(e.target.value)}
                className="w-full accent-[#111827] cursor-pointer"
              />
            </div>

            <div className="pt-2 border-t border-[var(--border-color)] space-y-1.5 text-xs font-mono">
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Active Model</span>
                <span className="text-[var(--text-primary)] font-semibold flex items-center gap-1">
                  <Cpu className="w-3.5 h-3.5" strokeWidth={1.75} />
                  {cameraMetrics.model_name}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Raw / Processed</span>
                <span className="text-[var(--text-primary)]">
                  {cameraMetrics.raw_resolution || '--'} / {cameraMetrics.processed_resolution || '--'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Device / ImgSz</span>
                <span className="text-[var(--text-primary)]">
                  {cameraMetrics.device} / {cameraMetrics.inference_size}px
                </span>
              </div>
            </div>
          </div>

          {/* Class-wise Summary & Detected Objects */}
          <div className="industrial-card p-4 space-y-3">
            <h3 className="font-semibold text-[15px] text-[var(--text-primary)]">
              Detected Objects ({detections.length})
            </h3>
            {classSummary.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pb-2 border-b border-[var(--border-color)]">
                {classSummary.map((item) => (
                  <span
                    key={item.label}
                    className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] bg-[var(--bg-primary)] border text-[11px] font-mono font-medium text-[var(--text-primary)]"
                    style={{ borderColor: item.color }}
                  >
                    <span className="w-2 h-2 rounded-[2px]" style={{ backgroundColor: item.color }} />
                    {item.label} ×{item.count}
                  </span>
                ))}
              </div>
            )}
            {detections.length === 0 ? (
              <p className="text-xs font-mono text-[var(--text-secondary)]">
                {!cameraEnabled
                  ? 'Camera turned OFF. Inference paused.'
                  : cameraConnected
                  ? 'No objects currently detected.'
                  : 'Camera offline. Connect ESP32-CAM to run live inference.'}
              </p>
            ) : (
              <div className="space-y-2 text-xs font-mono">
                {detections.map((d, i) => (
                  <div
                    key={`${d.label}-${i}`}
                    className="p-2 rounded-[4px] bg-[var(--bg-primary)] border flex items-center justify-between"
                    style={{ borderColor: d.color }}
                  >
                    <span className="font-medium text-[var(--text-primary)] flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                      {d.label}
                    </span>
                    <span
                      className="px-1.5 py-0.5 rounded-[3px] text-[#FFFFFF] font-semibold text-[11px]"
                      style={{ backgroundColor: d.color }}
                    >
                      {d.confidence_pct}%
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Separate Custom Educational Demonstration Model Status */}
          <div className="industrial-card p-4 space-y-3">
            <h3 className="font-semibold text-[15px] text-[var(--text-primary)] flex items-center gap-2">
              <FolderCheck className="w-4 h-4" strokeWidth={1.75} />
              Educational Demo Prop Model
            </h3>

            <div className="grid grid-cols-2 gap-1.5">
              <button
                onClick={() => switchModelMode('pretrained')}
                className={`py-1.5 px-2 rounded-[4px] border text-[11px] font-mono ${
                  cameraMetrics.model_mode === 'pretrained'
                    ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20 font-semibold'
                    : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
                }`}
              >
                80-Class COCO
              </button>
              <button
                onClick={() => switchModelMode('combined')}
                className={`py-1.5 px-2 rounded-[4px] border text-[11px] font-mono ${
                  cameraMetrics.model_mode === 'combined'
                    ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20 font-semibold'
                    : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] border-[var(--border-color)]'
                }`}
              >
                COCO + Demo Prop
              </button>
            </div>

            {modeError && (
              <div className="p-2 rounded-[4px] bg-[#EF4444]/10 border border-[#EF4444]/30 text-[11px] font-mono text-[#EF4444] flex items-start gap-1.5">
                <CircleAlert className="w-4 h-4 shrink-0 mt-0.5" strokeWidth={1.75} />
                <span>{modeError}</span>
              </div>
            )}

            <div className="p-2.5 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-[11px] font-mono space-y-1">
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Dataset Ready</span>
                <span className="font-semibold text-[var(--text-primary)]">
                  {datasetStatus?.dataset_ready ? 'YES' : 'NO (Dataset Required)'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Train / Val Pairs</span>
                <span className="text-[var(--text-primary)]">
                  {datasetStatus?.splits?.train?.valid_pairs ?? 0} / {datasetStatus?.splits?.val?.valid_pairs ?? 0}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">Custom Weights</span>
                <span className="text-[var(--text-primary)]">
                  {datasetStatus?.custom_model_available ? datasetStatus.custom_model_name : 'Not trained'}
                </span>
              </div>
            </div>

            {datasetStatus?.last_evaluation && (
              <div className="text-[11px] font-mono text-[var(--text-primary)]">
                Precision: {datasetStatus.last_evaluation.precision} · Recall: {datasetStatus.last_evaluation.recall}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CameraPage;
