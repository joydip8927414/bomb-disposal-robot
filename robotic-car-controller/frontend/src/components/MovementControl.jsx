import React, { useState } from 'react';
import { useRobot } from '../context/RobotContext';
import VirtualJoystick from './VirtualJoystick';
import {
  ArrowUp,
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUpLeft,
  ArrowUpRight,
  ArrowDownLeft,
  ArrowDownRight,
  RotateCcw,
  RotateCw,
  Square,
  Gauge,
  Sliders,
} from 'lucide-react';

const MovementControl = () => {
  const { sendCarDirection, speed, setSpeed, emergencyStop, telemetry } = useRobot();
  const [controlMode, setControlMode] = useState('dpad');
  const rpms = telemetry.motion?.wheel_rpms || { FL: 0, FR: 0, RL: 0, RR: 0 };
  const currentDirection = telemetry.motion?.direction || 'stop';

  const move = (dir) => {
    if (emergencyStop) return;
    sendCarDirection(dir);
  };

  const stop = () => {
    sendCarDirection('stop');
  };

  const btnClass = (active = false) =>
    `p-3 rounded-[6px] border font-medium flex items-center justify-center ${
      active
        ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20'
        : 'bg-[var(--bg-primary)] hover:border-[var(--text-secondary)] border-[var(--border-color)] text-[var(--text-primary)]'
    }`;

  return (
    <div className="industrial-card p-4 flex flex-col gap-4">
      <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-3">
        <div className="flex items-center gap-2">
          <Gauge className="w-4 h-4 text-[var(--text-primary)]" strokeWidth={1.75} />
          <h2 className="font-semibold text-[15px] text-[var(--text-primary)]">
            Mecanum Drive (Simulated)
          </h2>
        </div>
        <div className="flex rounded-[4px] bg-[var(--bg-primary)] p-0.5 border border-[var(--border-color)]">
          <button
            onClick={() => setControlMode('dpad')}
            className={`px-2.5 py-1 text-[11px] font-mono rounded-[3px] ${
              controlMode === 'dpad'
                ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            D-Pad
          </button>
          <button
            onClick={() => setControlMode('joystick')}
            className={`px-2.5 py-1 text-[11px] font-mono rounded-[3px] ${
              controlMode === 'joystick'
                ? 'bg-[#B6FF00] text-[#111827] font-semibold'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            Joystick
          </button>
        </div>
      </div>

      <div className="flex flex-col items-center justify-center py-2 min-h-[210px]">
        {controlMode === 'dpad' ? (
          <div className="grid grid-cols-3 gap-2 w-52 max-w-full select-none">
            <button onMouseDown={() => move('forward_left')} onMouseUp={stop} onTouchStart={() => move('forward_left')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'forward_left')} title="Forward-Left">
              <ArrowUpLeft className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onMouseDown={() => move('forward')} onMouseUp={stop} onTouchStart={() => move('forward')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'forward')} title="Forward">
              <ArrowUp className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onMouseDown={() => move('forward_right')} onMouseUp={stop} onTouchStart={() => move('forward_right')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'forward_right')} title="Forward-Right">
              <ArrowUpRight className="w-4 h-4" strokeWidth={1.75} />
            </button>

            <button onMouseDown={() => move('left')} onMouseUp={stop} onTouchStart={() => move('left')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'left')} title="Strafe Left">
              <ArrowLeft className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onClick={stop} className="p-3 rounded-[6px] bg-[#EF4444]/10 hover:bg-[#EF4444]/20 border border-[#EF4444]/40 text-[#EF4444] flex items-center justify-center" title="Stop">
              <Square className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onMouseDown={() => move('right')} onMouseUp={stop} onTouchStart={() => move('right')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'right')} title="Strafe Right">
              <ArrowRight className="w-4 h-4" strokeWidth={1.75} />
            </button>

            <button onMouseDown={() => move('backward_left')} onMouseUp={stop} onTouchStart={() => move('backward_left')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'backward_left')} title="Backward-Left">
              <ArrowDownLeft className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onMouseDown={() => move('backward')} onMouseUp={stop} onTouchStart={() => move('backward')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'backward')} title="Backward">
              <ArrowDown className="w-4 h-4" strokeWidth={1.75} />
            </button>
            <button onMouseDown={() => move('backward_right')} onMouseUp={stop} onTouchStart={() => move('backward_right')} onTouchEnd={stop} disabled={emergencyStop} className={btnClass(currentDirection === 'backward_right')} title="Backward-Right">
              <ArrowDownRight className="w-4 h-4" strokeWidth={1.75} />
            </button>
          </div>
        ) : (
          <VirtualJoystick />
        )}

        <div className="flex items-center gap-2 mt-3">
          <button
            onMouseDown={() => move('rotate_left')}
            onMouseUp={stop}
            onTouchStart={() => move('rotate_left')}
            onTouchEnd={stop}
            disabled={emergencyStop}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] hover:border-[var(--text-secondary)]"
          >
            <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.75} />
            <span>Yaw Left</span>
          </button>
          <button
            onMouseDown={() => move('rotate_right')}
            onMouseUp={stop}
            onTouchStart={() => move('rotate_right')}
            onTouchEnd={stop}
            disabled={emergencyStop}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] text-xs font-mono text-[var(--text-primary)] hover:border-[var(--text-secondary)]"
          >
            <span>Yaw Right</span>
            <RotateCw className="w-3.5 h-3.5" strokeWidth={1.75} />
          </button>
        </div>
      </div>

      <div className="space-y-2 pt-2 border-t border-[var(--border-color)]">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[var(--text-secondary)] flex items-center gap-1.5 font-medium">
            <Sliders className="w-3.5 h-3.5 text-[var(--text-primary)]" strokeWidth={1.75} />
            Drive Speed (Simulated)
          </span>
          <span className="font-mono text-[var(--text-primary)] font-semibold">{speed} / 255</span>
        </div>
        <input
          type="range"
          min="50"
          max="255"
          value={speed}
          onChange={(e) => setSpeed(Number(e.target.value))}
          disabled={emergencyStop}
          className="w-full accent-[#111827] cursor-pointer"
        />
        <div className="flex justify-between gap-1 pt-1">
          {[80, 140, 200, 255].map((val) => (
            <button
              key={val}
              onClick={() => setSpeed(val)}
              className={`flex-1 py-1 rounded-[4px] text-[11px] font-mono border ${
                speed === val
                  ? 'bg-[#B6FF00] text-[#111827] border-[#111827]/20 font-semibold'
                  : 'bg-[var(--bg-primary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] border-[var(--border-color)]'
              }`}
            >
              {Math.round((val / 255) * 100)}%
            </button>
          ))}
        </div>
      </div>

      <div className="pt-2 border-t border-[var(--border-color)]">
        <div className="text-[11px] font-mono text-[var(--text-secondary)] mb-2">
          Simulated Wheel RPM
        </div>
        <div className="grid grid-cols-2 gap-2 text-[12px] font-mono">
          {['FL', 'FR', 'RL', 'RR'].map((wheel) => (
            <div key={wheel} className="p-2 rounded-[4px] bg-[var(--bg-primary)] border border-[var(--border-color)] flex justify-between">
              <span className="text-[var(--text-secondary)]">{wheel}</span>
              <span className={rpms[wheel] !== 0 ? 'text-[var(--text-primary)] font-semibold' : 'text-[var(--text-secondary)]'}>
                {Math.round(rpms[wheel])}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default MovementControl;
