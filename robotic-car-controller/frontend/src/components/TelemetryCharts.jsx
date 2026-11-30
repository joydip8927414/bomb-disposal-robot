import React, { useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { robotApi } from '../services/api';
import { useRobot } from '../context/RobotContext';
import { Activity, BatteryMedium, Zap, Thermometer } from 'lucide-react';

const TelemetryCharts = () => {
  const { resolvedTheme } = useRobot();
  const [data, setData] = useState([]);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const res = await robotApi.getTelemetryHistory();
        if (res.data?.success && res.data.history) {
          setData(res.data.history);
        }
      } catch (err) {
        console.warn('Telemetry chart fetch error', err);
      }
    };

    fetchHistory();
    const interval = setInterval(fetchHistory, 2000);
    return () => clearInterval(interval);
  }, []);

  const isDark = resolvedTheme === 'dark';
  const gridStroke = isDark ? '#303238' : '#E2E8F0';
  const axisStroke = isDark ? '#A1A1AA' : '#64748B';
  const linePrimary = isDark ? '#B6FF00' : '#111827';
  const tooltipStyle = {
    backgroundColor: isDark ? '#191B1E' : '#FFFFFF',
    borderColor: isDark ? '#303238' : '#E2E8F0',
    color: isDark ? '#F4F4F5' : '#111827',
    fontSize: '11px',
  };

  return (
    <div className="industrial-card p-4 flex flex-col gap-4">
      <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-3">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
          <h2 className="font-semibold text-[15px] text-[var(--text-primary)]">
            Simulated Rover Telemetry
          </h2>
        </div>
        <span className="text-[11px] font-mono px-2 py-0.5 rounded-[4px] bg-[var(--bg-primary)] text-[var(--text-secondary)] border border-[var(--border-color)]">
          Simulated
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-3 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
              <BatteryMedium className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
              3S LiPo Voltage (Sim)
            </span>
            <span className="text-[var(--text-primary)] font-semibold">
              {data.length > 0 ? `${data[data.length - 1].voltage} V` : '--'}
            </span>
          </div>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="time" stroke={axisStroke} tick={{ fontSize: 9 }} />
                <YAxis domain={[10.5, 12.6]} stroke={axisStroke} tick={{ fontSize: 9 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="voltage" stroke={linePrimary} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-3 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
              <Zap className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
              Current Load (Sim)
            </span>
            <span className="text-[var(--text-primary)] font-semibold">
              {data.length > 0 ? `${data[data.length - 1].current} A` : '--'}
            </span>
          </div>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="time" stroke={axisStroke} tick={{ fontSize: 9 }} />
                <YAxis domain={[0, 3.0]} stroke={axisStroke} tick={{ fontSize: 9 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="current" stroke={axisStroke} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-3 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
              <Activity className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
              Wheel RPM (FL / FR Sim)
            </span>
          </div>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="time" stroke={axisStroke} tick={{ fontSize: 9 }} />
                <YAxis domain={[0, 240]} stroke={axisStroke} tick={{ fontSize: 9 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="rpm_fl" stroke={linePrimary} strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="rpm_fr" stroke={axisStroke} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-3 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex flex-col gap-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
              <Thermometer className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
              System Temp (Sim)
            </span>
            <span className="text-[var(--text-primary)] font-semibold">
              {data.length > 0 ? `${data[data.length - 1].temp} °C` : '--'}
            </span>
          </div>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                <XAxis dataKey="time" stroke={axisStroke} tick={{ fontSize: 9 }} />
                <YAxis domain={[30, 60]} stroke={axisStroke} tick={{ fontSize: 9 }} />
                <Tooltip contentStyle={tooltipStyle} />
                <Line type="monotone" dataKey="temp" stroke="#EF4444" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TelemetryCharts;
