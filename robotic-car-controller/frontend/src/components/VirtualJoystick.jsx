import React, { useState, useRef, useEffect } from 'react';
import { useRobot } from '../context/RobotContext';
import { Disc3 } from 'lucide-react';

const VirtualJoystick = () => {
  const { sendJoystickMove, emergencyStop } = useRobot();
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const padRef = useRef(null);

  const radius = 64;

  const handlePointerStart = (e) => {
    if (emergencyStop) return;
    setIsDragging(true);
    updateVector(e);
  };

  const updateVector = (e) => {
    if (!padRef.current) return;
    const rect = padRef.current.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;

    const clientX = e.clientX ?? (e.touches && e.touches[0].clientX);
    const clientY = e.clientY ?? (e.touches && e.touches[0].clientY);

    let dx = clientX - centerX;
    let dy = clientY - centerY;
    const dist = Math.sqrt(dx * dx + dy * dy);

    if (dist > radius) {
      dx = (dx / dist) * radius;
      dy = (dy / dist) * radius;
    }

    setPosition({ x: dx, y: dy });
    const normX = Number((dx / radius).toFixed(2));
    const normY = Number((-dy / radius).toFixed(2));
    sendJoystickMove(normX, normY);
  };

  const handlePointerEnd = () => {
    setIsDragging(false);
    setPosition({ x: 0, y: 0 });
    sendJoystickMove(0, 0);
  };

  useEffect(() => {
    const handleMove = (e) => {
      if (isDragging) updateVector(e);
    };
    const handleUp = () => {
      if (isDragging) handlePointerEnd();
    };

    window.addEventListener('mousemove', handleMove);
    window.addEventListener('mouseup', handleUp);
    window.addEventListener('touchmove', handleMove);
    window.addEventListener('touchend', handleUp);

    return () => {
      window.removeEventListener('mousemove', handleMove);
      window.removeEventListener('mouseup', handleUp);
      window.removeEventListener('touchmove', handleMove);
      window.removeEventListener('touchend', handleUp);
    };
  }, [isDragging]);

  return (
    <div className="flex flex-col items-center">
      <div
        ref={padRef}
        onMouseDown={handlePointerStart}
        onTouchStart={handlePointerStart}
        className={`relative w-36 h-36 rounded-full bg-[var(--bg-primary)] border-2 flex items-center justify-center cursor-pointer select-none ${
          emergencyStop
            ? 'border-[#EF4444]/50 opacity-60 cursor-not-allowed'
            : isDragging
            ? 'border-[var(--text-primary)]'
            : 'border-[var(--border-color)] hover:border-[var(--text-secondary)]'
        }`}
      >
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div className="w-full h-px bg-[var(--border-color)]" />
          <div className="h-full w-px bg-[var(--border-color)] absolute" />
          <div className="w-20 h-20 rounded-full border border-[var(--border-color)]" />
        </div>

        <div
          className={`w-12 h-12 rounded-full flex items-center justify-center border ${
            isDragging
              ? 'bg-[#B6FF00] border-[#111827] text-[#111827]'
              : 'bg-[var(--bg-surface)] border-[var(--border-color)] text-[var(--text-primary)]'
          }`}
          style={{
            transform: `translate3d(${position.x}px, ${position.y}px, 0)`,
          }}
        >
          <Disc3 className="w-5 h-5" strokeWidth={1.75} />
        </div>
      </div>

      <div className="mt-2 text-[11px] font-mono text-[var(--text-secondary)]">
        X: {(position.x / radius).toFixed(2)} · Y: {(-position.y / radius).toFixed(2)}
      </div>
    </div>
  );
};

export default VirtualJoystick;
