import React from 'react';
import SystemLogs from '../components/SystemLogs';
import { Activity } from 'lucide-react';

const LogsPage = () => {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-[22px] font-semibold text-[var(--text-primary)] flex items-center gap-2 tracking-tight">
          <Activity className="w-5 h-5" />
          System Activity Logs
        </h2>
        <p className="text-[12px] text-[var(--text-secondary)]">
          SQLite-persisted log stream covering camera status, YOLO26 startup, and simulation controls
        </p>
      </div>

      <SystemLogs />
    </div>
  );
};

export default LogsPage;
