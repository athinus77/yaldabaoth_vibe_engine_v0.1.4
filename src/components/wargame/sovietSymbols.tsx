import React from 'react';
import { UnitBranch } from '../../types/wargame';

const PAPER = '#F8F4EA';
const INK = '#1E1B18';

/**
 * Pure, decoupled Soviet-style operational symbol registry (Ancient -> Modern).
 * Every symbol is centered at (0, 0) within a ~36x36 bounding box.
 */
export function renderSovietSymbol(
  branch: UnitBranch,
  color: string,
  headingDeg = 0
): React.ReactNode {
  switch (branch) {
    // ================= 1. ANCIENT & CLASSICAL =================
    case 'phalanx':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <rect x={-16} y={-5} width={32} height={11} rx={2} fill={PAPER} stroke={color} strokeWidth={2.4} />
          {[-10, -3, 3, 10].map((x) => (
            <line key={x} x1={x} y1={-5} x2={x} y2={-16} stroke={color} strokeWidth={2} />
          ))}
        </g>
      );
    case 'archer':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <path d="M -12 10 Q 0 -10 12 10" fill="none" stroke={color} strokeWidth={2.4} />
          <line x1={-12} y1={10} x2={12} y2={10} stroke={color} strokeWidth={1.4} />
          <line x1={0} y1={12} x2={0} y2={-14} stroke={color} strokeWidth={2} />
          <polygon points="0,-18 4,-11 -4,-11" fill={color} />
        </g>
      );
    case 'chariot':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <rect x={-10} y={-8} width={20} height={14} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <circle cx={-13} cy={4} r={5} fill="none" stroke={color} strokeWidth={2} />
          <circle cx={13} cy={4} r={5} fill="none" stroke={color} strokeWidth={2} />
          <line x1={0} y1={-8} x2={0} y2={-17} stroke={color} strokeWidth={2.2} />
        </g>
      );
    case 'cavalry':
      return (
        <g>
          <rect x={-16} y={-10} width={32} height={20} fill={PAPER} stroke={color} strokeWidth={2.4} />
          <line x1={-16} y1={10} x2={16} y2={-10} stroke={color} strokeWidth={2.6} />
        </g>
      );
    case 'siege':
      return (
        <g>
          <line x1={-14} y1={11} x2={14} y2={11} stroke={color} strokeWidth={2.6} />
          <line x1={-6} y1={11} x2={8} y2={-12} stroke={color} strokeWidth={2.4} />
          <line x1={6} y1={11} x2={0} y2={0} stroke={color} strokeWidth={2} />
          <circle cx={10} cy={-14} r={4} fill={color} />
        </g>
      );
    case 'galley':
      return (
        <g>
          <path d="M -17 2 L 13 2 L 19 -2 L 13 -5 L -14 -5 Z" fill={PAPER} stroke={color} strokeWidth={2.2} />
          {[-8, -2, 4, 10].map((x) => (
            <line key={x} x1={x} y1={2} x2={x - 3} y2={10} stroke={color} strokeWidth={1.6} />
          ))}
        </g>
      );
    case 'camp':
      return (
        <g>
          <rect x={-15} y={-11} width={30} height={22} fill={PAPER} stroke={color} strokeWidth={2.2} strokeDasharray="5 2" />
          <polygon points="-7,6 0,-7 7,6" fill={color} />
        </g>
      );

    // ================= 2. GUNPOWDER & NAPOLEONIC =================
    case 'musketeer':
      return (
        <g>
          <rect x={-18} y={-7} width={36} height={14} fill={PAPER} stroke={color} strokeWidth={2.4} />
          <line x1={-14} y1={-5} x2={14} y2={5} stroke={color} strokeWidth={1.8} />
          <line x1={14} y1={-5} x2={-14} y2={5} stroke={color} strokeWidth={1.8} />
        </g>
      );
    case 'cannon':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <line x1={-10} y1={4} x2={16} y2={-6} stroke={color} strokeWidth={4} strokeLinecap="round" />
          <circle cx={-4} cy={6} r={7} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <circle cx={-4} cy={6} r={2} fill={color} />
        </g>
      );
    case 'sail_ship':
      return (
        <g>
          <path d="M -15 6 L 15 6 L 11 12 L -11 12 Z" fill={color} />
          <line x1={0} y1={6} x2={0} y2={-15} stroke={color} strokeWidth={2} />
          <path d="M 0 -13 Q 11 -6 0 2 Z" fill={PAPER} stroke={color} strokeWidth={1.8} />
        </g>
      );
    case 'fort':
      return (
        <polygon
          points="0,-15 5,-5 15,-5 7,3 11,14 0,7 -11,14 -7,3 -15,-5 -5,-5"
          fill={PAPER}
          stroke={color}
          strokeWidth={2.2}
        />
      );

    // ================= 3. INDUSTRIAL & WWII SOVIET STANDARD =================
    case 'hq':
      return (
        <g>
          <line x1={-12} y1={14} x2={-12} y2={-18} stroke={color} strokeWidth={2.6} />
          <polygon points="-12,-18 16,-18 9,-10 16,-2 -12,-2" fill={color} stroke={INK} strokeWidth={1.2} />
          <circle cx={-12} cy={14} r={3} fill={color} />
        </g>
      );
    case 'infantry':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <path d="M -16 10 Q 0 -14 16 10 Z" fill={PAPER} stroke={color} strokeWidth={2.4} />
          <line x1={-9} y1={6} x2={9} y2={-3} stroke={color} strokeWidth={1.8} />
          <line x1={9} y1={6} x2={-9} y2={-3} stroke={color} strokeWidth={1.8} />
        </g>
      );
    case 'armor':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <rect x={-18} y={-8} width={36} height={16} rx={8} fill={PAPER} stroke={color} strokeWidth={2.6} />
          <circle cx={0} cy={0} r={5} fill={color} />
          <line x1={4} y1={0} x2={22} y2={0} stroke={color} strokeWidth={2.6} strokeLinecap="round" />
        </g>
      );
    case 'artillery':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <path d="M -14 8 A 14 14 0 0 1 14 8" fill="none" stroke={color} strokeWidth={2.8} />
          <circle cx={0} cy={6} r={4} fill={color} />
          <line x1={0} y1={2} x2={0} y2={-15} stroke={color} strokeWidth={2.2} />
          <polygon points="0,-19 4,-12 -4,-12" fill={color} />
        </g>
      );
    case 'rocket_artillery':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <path d="M -14 9 A 14 14 0 0 1 14 9" fill="none" stroke={color} strokeWidth={2.6} />
          {[-7, 0, 7].map((x) => (
            <g key={x}>
              <line x1={x} y1={4} x2={x} y2={-13} stroke={color} strokeWidth={2} />
              <polygon points={`${x},-17 ${x + 3},-11 ${x - 3},-11`} fill={color} />
            </g>
          ))}
        </g>
      );
    case 'airborne':
      return (
        <g>
          <path d="M -14 -3 A 14 14 0 0 1 14 -3 Z" fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={-12} y1={-3} x2={0} y2={11} stroke={color} strokeWidth={1.6} />
          <line x1={12} y1={-3} x2={0} y2={11} stroke={color} strokeWidth={1.6} />
          <circle cx={0} cy={12} r={3} fill={color} />
        </g>
      );
    case 'engineer':
      return (
        <g>
          <rect x={-16} y={-10} width={32} height={20} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <path d="M -11 5 L -11 -4 L 11 -4 L 11 5 M 0 -4 L 0 5" fill="none" stroke={color} strokeWidth={2.2} />
        </g>
      );
    case 'supply_depot':
      return (
        <g>
          <rect x={-14} y={-10} width={28} height={16} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={-14} y1={-2} x2={14} y2={-2} stroke={color} strokeWidth={1.8} />
          <circle cx={-8} cy={10} r={3.5} fill={color} />
          <circle cx={8} cy={10} r={3.5} fill={color} />
        </g>
      );
    case 'navy':
      return (
        <g>
          <circle cx={0} cy={0} r={14} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={0} y1={-8} x2={0} y2={7} stroke={color} strokeWidth={2} />
          <path d="M -7 2 Q 0 10 7 2" fill="none" stroke={color} strokeWidth={2} />
        </g>
      );
    case 'air':
      return (
        <g>
          <circle cx={0} cy={0} r={14} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <polygon points="0,-10 3,-2 11,1 3,3 2,9 0,7 -2,9 -3,3 -11,1 -3,-2" fill={color} />
        </g>
      );

    // ================= 4. MODERN & INFORMATION AGE =================
    case 'missile':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <path d="M 0 -17 L 5 -6 L 5 10 L 9 14 L -9 14 L -5 10 L -5 -6 Z" fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={0} y1={-14} x2={0} y2={12} stroke={color} strokeWidth={1.8} />
        </g>
      );
    case 'air_defense':
      return (
        <g>
          <path d="M -15 9 A 15 15 0 0 1 15 9" fill={PAPER} stroke={color} strokeWidth={2.4} />
          <line x1={0} y1={9} x2={0} y2={-16} stroke={color} strokeWidth={2.4} />
          <polygon points="0,-20 5,-11 -5,-11" fill={color} />
        </g>
      );
    case 'radar':
      return (
        <g>
          <path d="M -12 -10 A 14 14 0 0 0 10 10" fill="none" stroke={color} strokeWidth={2.8} />
          <line x1={-2} y1={-2} x2={12} y2={-12} stroke={color} strokeWidth={2} />
          <polyline points="2,-12 7,-7 12,-14" fill="none" stroke={color} strokeWidth={1.8} />
        </g>
      );
    case 'helicopter':
      return (
        <g>
          <line x1={-16} y1={-8} x2={16} y2={-8} stroke={color} strokeWidth={2.6} />
          <line x1={0} y1={-8} x2={0} y2={0} stroke={color} strokeWidth={2} />
          <ellipse cx={-3} cy={4} rx={10} ry={6} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={7} y1={4} x2={16} y2={4} stroke={color} strokeWidth={2.2} />
        </g>
      );
    case 'drone':
      return (
        <g transform={`rotate(${headingDeg})`}>
          <polygon points="0,-15 16,10 0,4 -16,10" fill={PAPER} stroke={color} strokeWidth={2.2} />
          <circle cx={0} cy={-2} r={2.5} fill={color} />
        </g>
      );
    case 'carrier':
      return (
        <g>
          <polygon points="-18,-6 14,-8 19,0 14,8 -18,6" fill={PAPER} stroke={color} strokeWidth={2.2} />
          <line x1={-12} y1={-4} x2={12} y2={4} stroke={color} strokeWidth={2} strokeDasharray="4 2" />
          <rect x={-4} y={-9} width={8} height={4} fill={color} />
        </g>
      );
    case 'submarine':
      return (
        <g>
          <ellipse cx={0} cy={4} rx={17} ry={6} fill={PAPER} stroke={color} strokeWidth={2.2} />
          <rect x={-4} y={-7} width={7} height={7} fill={color} />
          <line x1={0} y1={-7} x2={0} y2={-13} stroke={color} strokeWidth={2} />
        </g>
      );
  }
}
