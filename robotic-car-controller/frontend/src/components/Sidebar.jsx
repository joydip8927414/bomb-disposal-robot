import React from 'react';
import { useRobot } from '../context/RobotContext';
import {
  LayoutDashboard,
  Camera,
  Cpu,
  Activity,
  ScrollText,
  Settings2,
  ShieldCheck,
} from 'lucide-react';

const Sidebar = () => {
  const { activeTab, setActiveTab } = useRobot();

  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'camera', label: 'Live Camera', icon: Camera },
    { id: 'simulation', label: 'Simulation', icon: Cpu },
    { id: 'analytics', label: 'Analytics', icon: Activity },
    { id: 'logs', label: 'Activity Logs', icon: ScrollText },
    { id: 'settings', label: 'Settings', icon: Settings2 },
  ];

  return (
    <aside className="w-16 md:w-52 bg-[var(--bg-surface)] border-r border-[var(--border-color)] flex flex-col justify-between py-4 select-none shrink-0">
      <div className="space-y-1 px-2">
        <div className="px-3 py-1.5 text-[11px] font-mono text-[var(--text-secondary)] hidden md:block">
          Workspace
        </div>
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              title={item.label}
              className={`w-full flex items-center gap-3 px-3 py-2 rounded-[6px] text-[14px] font-medium ${
                isActive
                  ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-primary)]'
              }`}
            >
              <Icon className="w-[18px] h-[18px] shrink-0" strokeWidth={1.75} />
              <span className="hidden md:inline truncate">{item.label}</span>
            </button>
          );
        })}
      </div>

      <div className="px-3 hidden md:block">
        <div className="p-3 rounded-[6px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-[12px] text-[var(--text-secondary)] space-y-1">
          <div className="flex items-center gap-1.5 text-[var(--text-primary)] font-semibold text-[12px]">
            <ShieldCheck className="w-4 h-4" strokeWidth={1.75} />
            Simulation Mode
          </div>
          <p className="text-[11px] leading-relaxed">
            Actuator commands stay simulated. Computer vision runs independently on live frames.
          </p>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
