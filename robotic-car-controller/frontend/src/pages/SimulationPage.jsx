import React, { useRef, useEffect } from 'react';
import { useRobot } from '../context/RobotContext';
import MovementControl from '../components/MovementControl';
import RoboticArmControl from '../components/RoboticArmControl';
import { Cpu, Compass, Rotate3d, ShieldCheck } from 'lucide-react';

const SimulationPage = () => {
  const { telemetry, resolvedTheme } = useRobot();
  const canvasRef = useRef(null);

  const heading = telemetry.motion?.heading || 0;
  const speed = telemetry.motion?.speed || 0;
  const direction = telemetry.motion?.direction || 'stop';
  const pos = telemetry.motion?.position || { x: 0, y: 0 };
  const joints = telemetry.arm?.joints || { base: 90, shoulder: 60, elbow: 90, gripper: 30 };
  const ee = telemetry.arm?.end_effector || { x: 0, y: 18.2, z: 12.5, reach_cm: 18.2 };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const isDark = resolvedTheme === 'dark';

    ctx.fillStyle = isDark ? '#101113' : '#F7F8FA';
    ctx.fillRect(0, 0, w, h);

    ctx.strokeStyle = isDark ? '#303238' : '#E2E8F0';
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 30) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += 30) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    const cx = w / 2;
    const cy = h / 2;

    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate((heading * Math.PI) / 180);

    ctx.fillStyle = isDark ? '#191B1E' : '#FFFFFF';
    ctx.strokeStyle = isDark ? '#F4F4F5' : '#111827';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(-45, -60, 90, 120, 6);
    ctx.fill();
    ctx.stroke();

    const drawWheel = (wx, wy) => {
      ctx.fillStyle = '#B6FF00';
      ctx.strokeStyle = isDark ? '#F4F4F5' : '#111827';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(wx - 9, wy - 16, 18, 32, 3);
      ctx.fill();
      ctx.stroke();
    };

    drawWheel(-45, -45);
    drawWheel(45, -45);
    drawWheel(-45, 45);
    drawWheel(45, 45);

    ctx.strokeStyle = '#EF4444';
    ctx.fillStyle = '#EF4444';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(0, -48);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(-5, -43);
    ctx.lineTo(0, -53);
    ctx.lineTo(5, -43);
    ctx.fill();

    ctx.restore();
  }, [heading, direction, resolvedTheme]);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-[22px] font-semibold text-[var(--text-primary)] flex items-center gap-2 tracking-tight">
          <Cpu className="w-5 h-5" />
          Kinematics Simulation Bench
        </h2>
        <p className="text-[12px] text-[var(--text-secondary)]">
          Simulated 4-wheel Mecanum chassis and 3-DOF robotic arm kinematics (no physical actuation)
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-6 industrial-card p-4 flex flex-col items-center justify-center">
          <div className="flex items-center justify-between w-full border-b border-[var(--border-color)] pb-2 mb-3">
            <span className="text-[12px] font-mono font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Compass className="w-4 h-4" />
              2D Chassis Arena (Simulated)
            </span>
            <span className="text-[11px] font-mono text-[var(--text-secondary)]">
              HDG: {heading}° | SPD: {speed}
            </span>
          </div>

          <canvas
            ref={canvasRef}
            width={380}
            height={300}
            className="rounded border border-[var(--border-color)] max-w-full"
          />

          <div className="mt-3 grid grid-cols-3 gap-2 w-full text-center text-xs font-mono">
            <div className="p-2 industrial-subcard">
              <span className="text-[var(--text-secondary)] text-[10px] block">Odom X</span>
              <span className="text-[var(--text-primary)] font-semibold">{pos.x} m</span>
            </div>
            <div className="p-2 industrial-subcard">
              <span className="text-[var(--text-secondary)] text-[10px] block">Odom Y</span>
              <span className="text-[var(--text-primary)] font-semibold">{pos.y} m</span>
            </div>
            <div className="p-2 industrial-subcard">
              <span className="text-[var(--text-secondary)] text-[10px] block">Mode</span>
              <span className="text-[var(--text-primary)] font-semibold uppercase text-[11px]">{direction}</span>
            </div>
          </div>
        </div>

        <div className="lg:col-span-6 industrial-card p-4 flex flex-col justify-between">
          <div className="border-b border-[var(--border-color)] pb-2 mb-3">
            <span className="text-[12px] font-mono font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Rotate3d className="w-4 h-4" />
              3-DOF Forward Kinematics Matrix (Simulated)
            </span>
          </div>

          <div className="space-y-3 font-mono text-xs">
            <div className="p-3 industrial-subcard space-y-2">
              <div className="text-[var(--text-secondary)] text-[11px]">JOINT ANGLES:</div>
              <div className="grid grid-cols-4 gap-2 text-center">
                {[
                  { label: 'Base', val: joints.base },
                  { label: 'Shoulder', val: joints.shoulder },
                  { label: 'Elbow', val: joints.elbow },
                  { label: 'Claw', val: joints.gripper },
                ].map((j) => (
                  <div key={j.label} className="p-1.5 rounded bg-[var(--bg-surface)] border border-[var(--border-color)]">
                    <span className="text-[10px] text-[var(--text-secondary)] block">{j.label}</span>
                    <span className="text-[var(--text-primary)] font-bold">{j.val}°</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-3 industrial-subcard space-y-2">
              <div className="text-[var(--text-secondary)] text-[11px]">END-EFFECTOR WORKSPACE:</div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-color)]">
                  <span className="text-[10px] text-[var(--text-secondary)] block">Position X</span>
                  <span className="text-[var(--text-primary)] font-bold text-sm">{ee.x} cm</span>
                </div>
                <div className="p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-color)]">
                  <span className="text-[10px] text-[var(--text-secondary)] block">Position Y</span>
                  <span className="text-[var(--text-primary)] font-bold text-sm">{ee.y} cm</span>
                </div>
                <div className="p-2 rounded bg-[var(--bg-surface)] border border-[var(--border-color)]">
                  <span className="text-[10px] text-[var(--text-secondary)] block">Position Z</span>
                  <span className="text-[var(--text-primary)] font-bold text-sm">{ee.z} cm</span>
                </div>
              </div>
            </div>

            <div className="p-2.5 rounded bg-[#B6FF00] border border-[#111827]/20 text-[#111827] text-[11px] font-semibold flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0" />
              <span>Workspace reach: {ee.reach_cm || 18.2} cm (simulation only)</span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <MovementControl />
        <RoboticArmControl />
      </div>
    </div>
  );
};

export default SimulationPage;
