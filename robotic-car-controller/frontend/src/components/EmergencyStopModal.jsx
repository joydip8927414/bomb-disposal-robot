import React from 'react';
import { useRobot } from '../context/RobotContext';
import { CircleAlert, ShieldCheck } from 'lucide-react';

const EmergencyStopModal = () => {
  const { emergencyStop, toggleEmergencyStop } = useRobot();

  if (!emergencyStop) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#101113]/75">
      <div className="industrial-card w-full max-w-md p-6 border-2 border-[#EF4444] text-center space-y-5">
        <div className="flex justify-center">
          <div className="w-14 h-14 rounded-full bg-[#EF4444]/10 border border-[#EF4444] flex items-center justify-center">
            <CircleAlert className="w-7 h-7 text-[#EF4444]" strokeWidth={1.75} />
          </div>
        </div>

        <div className="space-y-1">
          <h2 className="text-[18px] font-semibold text-[#EF4444] font-mono">
            Emergency Stop Engaged
          </h2>
          <p className="text-[13px] text-[var(--text-secondary)]">
            Simulated drive motors and robotic arm actuators are locked.
          </p>
        </div>

        <div className="p-3 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] text-left space-y-1">
          <div>• Simulated Wheel RPMs: 0.0 (Locked)</div>
          <div>• Simulated Arm Servos: Disabled</div>
          <div>• Safety Loop: Active</div>
        </div>

        <button
          onClick={toggleEmergencyStop}
          className="w-full py-2.5 px-4 rounded-[6px] bg-[#B6FF00] hover:bg-[#A3E600] text-[#111827] font-semibold font-mono text-xs border border-[#111827]/20 flex items-center justify-center gap-2"
        >
          <ShieldCheck className="w-4 h-4" strokeWidth={1.75} />
          Disengage Stop &amp; Resume Simulation
        </button>
      </div>
    </div>
  );
};

export default EmergencyStopModal;
