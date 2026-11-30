import React from 'react';
import { useRobot } from '../context/RobotContext';
import { Bot, HandMetal, Rotate3d } from 'lucide-react';

const RoboticArmControl = () => {
  const { sendArmJoints, setArmPreset, telemetry, emergencyStop } = useRobot();

  const joints = telemetry.arm?.joints || { base: 90, shoulder: 60, elbow: 90, gripper: 30 };
  const ee = telemetry.arm?.end_effector || { x: 0, y: 18.2, z: 12.5, reach_cm: 18.2 };
  const gripperState = telemetry.arm?.gripper_state || 'CLOSED';

  const handleSliderChange = (jointName, value) => {
    if (emergencyStop) return;
    sendArmJoints({ [jointName]: Number(value) });
  };

  const presets = [
    { id: 'home', label: 'Home Rest' },
    { id: 'ground_pickup', label: 'Ground Reach' },
    { id: 'inspection', label: 'Inspect Pose' },
    { id: 'high_reach', label: 'High Reach' },
    { id: 'carry', label: 'Carry Pose' },
  ];

  return (
    <div className="industrial-card p-4 flex flex-col gap-4">
      <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-3">
        <div className="flex items-center gap-2">
          <Bot className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
          <h2 className="font-semibold text-[15px] text-[var(--text-primary)]">
            3-DOF Arm &amp; Gripper (Simulated)
          </h2>
        </div>
        <span className="text-[11px] font-mono px-2 py-0.5 rounded-[4px] bg-[#B6FF00] text-[#111827] font-semibold">
          SIM
        </span>
      </div>

      <div className="space-y-3">
        {[
          { key: 'base', label: 'Base Yaw', max: 180 },
          { key: 'shoulder', label: 'Shoulder Pitch', max: 180 },
          { key: 'elbow', label: 'Elbow Pitch', max: 180 },
        ].map(({ key, label, max }) => (
          <div key={key} className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-[var(--text-primary)] font-medium">{label}</span>
              <span className="font-mono text-[var(--text-primary)] font-semibold">{joints[key]}°</span>
            </div>
            <input
              type="range"
              min="0"
              max={max}
              value={joints[key]}
              onChange={(e) => handleSliderChange(key, e.target.value)}
              disabled={emergencyStop}
              className="w-full accent-[#111827] cursor-pointer"
            />
          </div>
        ))}

        <div className="space-y-1">
          <div className="flex justify-between text-xs">
            <span className="text-[var(--text-primary)] font-medium flex items-center gap-1.5">
              <HandMetal className="w-3.5 h-3.5" strokeWidth={1.75} />
              Gripper Claw: <span className="font-mono font-semibold">{gripperState}</span>
            </span>
            <span className="font-mono text-[var(--text-primary)] font-semibold">{joints.gripper}°</span>
          </div>
          <input
            type="range"
            min="0"
            max="90"
            value={joints.gripper}
            onChange={(e) => handleSliderChange('gripper', e.target.value)}
            disabled={emergencyStop}
            className="w-full accent-[#111827] cursor-pointer"
          />
        </div>
      </div>

      <div className="space-y-2 pt-2 border-t border-[var(--border-color)]">
        <span className="text-[11px] font-mono text-[var(--text-secondary)] block">
          Preset Arm Poses
        </span>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
          {presets.map((p) => (
            <button
              key={p.id}
              onClick={() => setArmPreset(p.id)}
              disabled={emergencyStop}
              className="py-1.5 px-2 rounded-[4px] bg-[var(--bg-primary)] hover:bg-[#B6FF00] hover:text-[#111827] border border-[var(--border-color)] text-[11px] font-mono text-[var(--text-primary)] text-center"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="pt-2 border-t border-[var(--border-color)]">
        <div className="text-[11px] font-mono text-[var(--text-secondary)] mb-2 flex items-center gap-1.5">
          <Rotate3d className="w-3.5 h-3.5 text-[var(--text-primary)]" strokeWidth={1.75} />
          Simulated End-Effector Coordinates
        </div>
        <div className="grid grid-cols-3 gap-2 text-center text-xs font-mono">
          <div className="p-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)]">
            <span className="text-[var(--text-secondary)] block text-[10px]">X (Lateral)</span>
            <span className="text-[var(--text-primary)] font-semibold">{ee.x} cm</span>
          </div>
          <div className="p-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)]">
            <span className="text-[var(--text-secondary)] block text-[10px]">Y (Forward)</span>
            <span className="text-[var(--text-primary)] font-semibold">{ee.y} cm</span>
          </div>
          <div className="p-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)]">
            <span className="text-[var(--text-secondary)] block text-[10px]">Z (Height)</span>
            <span className="text-[var(--text-primary)] font-semibold">{ee.z} cm</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RoboticArmControl;
