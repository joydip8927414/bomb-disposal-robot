import React, { useState } from 'react';
import CameraFeed from '../components/CameraFeed';
import MovementControl from '../components/MovementControl';
import RoboticArmControl from '../components/RoboticArmControl';
import TelemetryCharts from '../components/TelemetryCharts';
import SystemLogs from '../components/SystemLogs';
import { Bot, Navigation } from 'lucide-react';

const DashboardPage = () => {
  const [activeControlTab, setActiveControlTab] = useState('drive');

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        <div className="lg:col-span-7 xl:col-span-8">
          <CameraFeed />
        </div>

        <div className="lg:col-span-5 xl:col-span-4 flex flex-col gap-3">
          <div className="flex rounded-[6px] bg-[var(--bg-surface)] p-1 border border-[var(--border-color)]">
            <button
              onClick={() => setActiveControlTab('drive')}
              className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-[4px] font-mono text-xs font-medium ${
                activeControlTab === 'drive'
                  ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              <Navigation className="w-4 h-4" strokeWidth={1.75} />
              Mecanum Drive (Sim)
            </button>
            <button
              onClick={() => setActiveControlTab('arm')}
              className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-[4px] font-mono text-xs font-medium ${
                activeControlTab === 'arm'
                  ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
              }`}
            >
              <Bot className="w-4 h-4" strokeWidth={1.75} />
              Robotic Arm (Sim)
            </button>
          </div>

          {activeControlTab === 'drive' ? <MovementControl /> : <RoboticArmControl />}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 xl:col-span-8">
          <TelemetryCharts />
        </div>
        <div className="lg:col-span-5 xl:col-span-4">
          <SystemLogs />
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
