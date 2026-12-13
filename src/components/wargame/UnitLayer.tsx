import React from 'react';
import { WargameUnit } from '../../types/wargame';
import { clamp, easeOutCubic, sampleSmoothPath, slicePolyline } from '../../utils/wargameMath';
import { renderSovietSymbol } from './sovietSymbols';

interface UnitLayerProps {
  units: WargameUnit[];
  beatF: number;
  impact: number;
}

const SOVIET_FACTION_COLORS: Record<string, string> = {
  red: '#C81E1E',
  blue: '#1D4ED8',
  gold: '#B45309',
  green: '#15803D',
  neutral: '#475569',
};

export const UnitLayer: React.FC<UnitLayerProps> = ({ units, beatF, impact }) => {
  return (
    <g>
      {units.map((u) => {
        const appear = u.appearBeat ?? 1;
        if (beatF < appear) return null;

        let pos = u.position;
        if (u.movePath && u.movePath.length >= 2) {
          const ms = u.moveStartBeat ?? appear;
          const me = u.moveEndBeat ?? ms + 2;
          const mp = easeOutCubic(clamp((beatF - ms) / Math.max(0.1, me - ms)));
          const smooth = sampleSmoothPath(u.movePath, 16);
          pos = slicePolyline(smooth, mp).tip;
        }

        const color = u.color || SOVIET_FACTION_COLORS[u.faction] || '#C81E1E';
        const isDestroyed = u.status === 'destroyed';
        const isEngaged = u.status === 'engaged';
        const isEncircled = u.status === 'encircled';
        const scale = 1 + (isEngaged ? impact * 0.12 : impact * 0.04);
        const strength = clamp((u.strength ?? 100) / 100);

        return (
          <g
            key={u.id}
            transform={`translate(${pos[0].toFixed(1)}, ${pos[1].toFixed(1)}) scale(${scale.toFixed(3)})`}
            opacity={isDestroyed ? 0.4 : 1}
          >
            {isEncircled ? (
              <circle cx={0} cy={0} r={27 + impact * 4} fill="none" stroke="#C81E1E" strokeWidth={2.5} strokeDasharray="6 4" />
            ) : null}

            {renderSovietSymbol(u.branch, color, u.headingDeg ?? 0)}

            {isDestroyed ? <line x1={-20} y1={-16} x2={20} y2={16} stroke="#1E1B18" strokeWidth={3} /> : null}

            {/* Strength bar */}
            <rect x={-18} y={17} width={36} height={4} rx={1.5} fill="rgba(30,27,24,0.35)" />
            <rect x={-18} y={17} width={36 * strength} height={4} rx={1.5} fill={color} />

            {/* Unit designation plate */}
            <g transform="translate(0, -24)">
              <rect x={-36} y={-9} width={72} height={15} rx={2} fill="rgba(248,244,234,0.92)" stroke={color} strokeWidth={1.1} />
              <text x={0} y={2} fill={color} fontSize={10.5} fontWeight={900} textAnchor="middle">
                {u.code}
              </text>
            </g>
            {u.label ? (
              <text x={0} y={32} fill="#1E1B18" fontSize={10.5} fontWeight={800} textAnchor="middle">
                {u.label}
              </text>
            ) : null}
          </g>
        );
      })}
    </g>
  );
};
