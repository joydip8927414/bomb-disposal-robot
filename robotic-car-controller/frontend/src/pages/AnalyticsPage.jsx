import React from 'react';
import TelemetryCharts from '../components/TelemetryCharts';
import { BatteryMedium, Activity, Zap, Cpu } from 'lucide-react';
import { useRobot } from '../context/RobotContext';

const AnalyticsPage = () => {
  const { telemetry, cameraMetrics } = useRobot();

  const battPct = telemetry.battery?.percentage ?? 0;
  const battVolts = telemetry.battery?.voltage ?? 0;
  const currentDraw = telemetry.power?.current_draw_a ?? 0;
  const mcuTemp = telemetry.thermal?.mcu_temp_c ?? 0;

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-[22px] font-semibold text-[var(--text-primary)] flex items-center gap-2 tracking-tight">
          <Activity className="w-5 h-5" />
          Telemetry &amp; Vision Analytics
        </h2>
        <p className="text-[12px] text-[var(--text-secondary)]">
          Simulated rover power/motion metrics alongside actual measured ESP32-CAM &amp; YOLO26 performance
        </p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="industrial-card p-4">
          <span className="text-[12px] text-[var(--text-secondary)] font-mono flex items-center gap-1.5">
            <BatteryMedium className="w-4 h-4 text-[var(--text-primary)]" />
            3S LiPo (Simulated)
          </span>
          <div className="mt-2">
            <span className="text-[20px] font-mono font-bold text-[var(--text-primary)] tabular-nums">
              {battVolts} V
            </span>
            <span className="text-[12px] text-[var(--text-secondary)] ml-2 font-mono">({battPct}%)</span>
          </div>
        </div>

        <div className="industrial-card p-4">
          <span className="text-[12px] text-[var(--text-secondary)] font-mono flex items-center gap-1.5">
            <Zap className="w-4 h-4 text-[var(--text-primary)]" />
            Current Load (Sim)
          </span>
          <div className="mt-2">
            <span className="text-[20px] font-mono font-bold text-[var(--text-primary)] tabular-nums">
              {currentDraw} A
            </span>
          </div>
        </div>

        <div className="industrial-card p-4">
          <span className="text-[12px] text-[var(--text-secondary)] font-mono flex items-center gap-1.5">
            <Activity className="w-4 h-4 text-[var(--text-primary)]" />
            Measured Vision FPS
          </span>
          <div className="mt-2">
            <span className="text-[20px] font-mono font-bold text-[var(--text-primary)] tabular-nums">
              {cameraMetrics.inference_fps} fps
            </span>
            <span className="text-[12px] text-[var(--text-secondary)] ml-2 font-mono">
              ({cameraMetrics.inference_latency_ms} ms)
            </span>
          </div>
        </div>

        <div className="industrial-card p-4">
          <span className="text-[12px] text-[var(--text-secondary)] font-mono flex items-center gap-1.5">
            <Cpu className="w-4 h-4 text-[var(--text-primary)]" />
            MCU Temp (Sim)
          </span>
          <div className="mt-2">
            <span className="text-[20px] font-mono font-bold text-[var(--text-primary)] tabular-nums">
              {mcuTemp} °C
            </span>
          </div>
        </div>
      </div>

      <TelemetryCharts />
    </div>
  );
};

export default AnalyticsPage;
