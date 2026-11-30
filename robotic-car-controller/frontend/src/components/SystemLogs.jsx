import React, { useState } from 'react';
import { useRobot } from '../context/RobotContext';
import { robotApi } from '../services/api';
import { ScrollText, Trash2, RefreshCw, AlertTriangle, Info, CircleAlert } from 'lucide-react';

const SystemLogs = () => {
  const { logs, fetchLogs } = useRobot();
  const [levelFilter, setLevelFilter] = useState('ALL');
  const [isClearing, setIsClearing] = useState(false);

  const handleClear = async () => {
    setIsClearing(true);
    await robotApi.clearLogs();
    await fetchLogs();
    setIsClearing(false);
  };

  const filteredLogs = logs.filter((log) => {
    if (levelFilter === 'ALL') return true;
    return log.level === levelFilter;
  });

  const getBadgeClass = (level) => {
    switch (level) {
      case 'ERROR':
        return 'bg-[#EF4444]/10 text-[#EF4444] border-[#EF4444]/30';
      case 'WARNING':
        return 'bg-[#F59E0B]/10 text-[#D97706] border-[#F59E0B]/30';
      default:
        return 'bg-[#B6FF00] text-[#111827] border-[#B6FF00]';
    }
  };

  const getIcon = (level) => {
    switch (level) {
      case 'ERROR':
        return <CircleAlert className="w-3.5 h-3.5 text-[#EF4444]" strokeWidth={1.75} />;
      case 'WARNING':
        return <AlertTriangle className="w-3.5 h-3.5 text-[#D97706]" strokeWidth={1.75} />;
      default:
        return <Info className="w-3.5 h-3.5 text-[var(--text-primary)]" strokeWidth={1.75} />;
    }
  };

  return (
    <div className="industrial-card p-4 flex flex-col gap-3">
      <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-3">
        <div className="flex items-center gap-2">
          <ScrollText className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
          <h2 className="font-semibold text-[15px] text-[var(--text-primary)]">
            System Activity Logs
          </h2>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded-[4px] bg-[var(--bg-primary)] text-[var(--text-secondary)] border border-[var(--border-color)]">
            {filteredLogs.length}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <select
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
            className="bg-[var(--bg-primary)] text-[var(--text-primary)] border border-[var(--border-color)] rounded-[4px] px-2 py-1 text-xs font-mono focus:outline-none"
          >
            <option value="ALL">All</option>
            <option value="INFO">INFO</option>
            <option value="WARNING">WARNING</option>
            <option value="ERROR">ERROR</option>
          </select>

          <button
            onClick={fetchLogs}
            className="p-1.5 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-[var(--text-primary)] hover:border-[var(--text-secondary)]"
            title="Refresh logs"
          >
            <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.75} />
          </button>

          <button
            onClick={handleClear}
            disabled={isClearing}
            className="p-1.5 rounded-[4px] bg-[var(--bg-primary)] hover:bg-[#EF4444]/10 text-[var(--text-secondary)] hover:text-[#EF4444] border border-[var(--border-color)]"
            title="Clear logs"
          >
            <Trash2 className="w-3.5 h-3.5" strokeWidth={1.75} />
          </button>
        </div>
      </div>

      <div className="overflow-y-auto max-h-64 space-y-1.5 font-mono text-xs pr-1">
        {filteredLogs.length === 0 ? (
          <div className="py-8 text-center text-[var(--text-secondary)] text-xs">
            No system activity logs recorded.
          </div>
        ) : (
          filteredLogs.map((log) => (
            <div
              key={log.id}
              className="flex items-start gap-2.5 p-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)]"
            >
              <div className="mt-0.5 shrink-0">{getIcon(log.level)}</div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap mb-0.5">
                  <span className={`px-1.5 py-0.2 rounded-[3px] text-[10px] font-semibold border ${getBadgeClass(log.level)}`}>
                    {log.level}
                  </span>
                  <span className="px-1.5 py-0.2 rounded-[3px] text-[10px] bg-[var(--bg-surface)] text-[var(--text-secondary)] border border-[var(--border-color)]">
                    {log.category}
                  </span>
                  <span className="text-[10px] text-[var(--text-secondary)] ml-auto">
                    {log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : '--:--:--'}
                  </span>
                </div>
                <div className="text-[var(--text-primary)] break-words leading-relaxed text-[11px]">
                  {log.message}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default SystemLogs;
