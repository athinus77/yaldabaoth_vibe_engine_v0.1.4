import React from 'react';
import { CombatEvent } from '../../types/wargame';
import { clamp, easeOutCubic } from '../../utils/wargameMath';

interface CombatLayerProps {
  events: CombatEvent[];
  beatF: number;
  impact: number;
  frame: number;
}

export const CombatLayer: React.FC<CombatLayerProps> = ({ events, beatF, impact, frame }) => {
  return (
    <g>
      {events.map((ev) => {
        if (beatF < ev.startBeat) return null;
        if (ev.endBeat && beatF > ev.endBeat) return null;

        const [x, y] = ev.position;
        const r = ev.radius ?? 44;
        const age = clamp((beatF - ev.startBeat) / 1.5);
        const color = ev.color || (ev.kind === 'capture' ? '#C81E1E' : '#EA580C');

        return (
          <g key={ev.id} transform={`translate(${x.toFixed(1)}, ${y.toFixed(1)})`}>
            {ev.kind === 'clash' ? (
              <g>
                <circle cx={0} cy={0} r={r * (0.4 + impact * 0.55)} fill={color} fillOpacity={0.22 + impact * 0.25} />
                <polygon
                  points="0,-24 6,-7 24,-7 10,4 15,22 0,11 -15,22 -10,4 -24,-7 -6,-7"
                  fill="#FACC15"
                  stroke="#C81E1E"
                  strokeWidth={2}
                  transform={`scale(${(0.75 + impact * 0.35).toFixed(2)}) rotate(${(frame * 2) % 360})`}
                />
              </g>
            ) : null}

            {ev.kind === 'barrage' ? (
              <g>
                <circle cx={0} cy={0} r={r} fill={color} fillOpacity={0.14} stroke={color} strokeWidth={2} strokeDasharray="6 4" />
                {[0, 1, 2, 3].map((k) => {
                  const ang = k * 1.57 + frame * 0.08;
                  const bx = Math.cos(ang) * r * 0.45;
                  const by = Math.sin(ang) * r * 0.45;
                  return <circle key={k} cx={bx} cy={by} r={5 + impact * 7} fill="#F97316" fillOpacity={0.75} />;
                })}
              </g>
            ) : null}

            {ev.kind === 'encirclement' ? (
              <g>
                <circle
                  cx={0}
                  cy={0}
                  r={r * (1.28 - easeOutCubic(age) * 0.28)}
                  fill="rgba(200, 30, 30, 0.12)"
                  stroke="#C81E1E"
                  strokeWidth={3.5}
                  strokeDasharray="12 6"
                  transform={`rotate(${(frame * 0.8) % 360})`}
                />
              </g>
            ) : null}

            {ev.kind === 'capture' ? (
              <g>
                <circle cx={0} cy={0} r={r * easeOutCubic(age)} fill="none" stroke={color} strokeWidth={3} opacity={1 - age * 0.6} />
                <line x1={0} y1={12} x2={0} y2={-18} stroke={color} strokeWidth={2.8} />
                <polygon points="0,-18 18,-12 0,-5" fill={color} />
              </g>
            ) : null}

            {ev.label ? (
              <g transform={`translate(0, ${(r + 16).toFixed(1)})`}>
                <rect x={-46} y={-10} width={92} height={19} rx={3} fill="rgba(24,20,16,0.88)" stroke={color} strokeWidth={1.1} />
                <text x={0} y={3} fill="#FEF08A" fontSize={11} fontWeight={800} textAnchor="middle">
                  {ev.label}
                </text>
              </g>
            ) : null}
          </g>
        );
      })}
    </g>
  );
};
