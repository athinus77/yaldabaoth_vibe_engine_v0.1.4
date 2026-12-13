import React from 'react';
import { staticFile } from 'remotion';
import { ControlZone, Frontline, GridStyle, MapTheme, Point2D, TerrainFeature } from '../../types/wargame';
import { clamp, easeOutCubic, pointsToSvgPath, sampleSmoothPath, slicePolyline } from '../../utils/wargameMath';

interface MapLayerProps {
  width: number;
  height: number;
  mapTheme: MapTheme;
  basemapImage?: string;
  gridStyle: GridStyle;
  scaleKm?: number;
  zones: ControlZone[];
  terrain: TerrainFeature[];
  frontlines: Frontline[];
  beatF: number;
  impact: number;
}

const PALETTES = {
  topo_day: {
    bg: '#E8DEC8',         // Authentic military topographic paper
    grid: 'rgba(82, 71, 53, 0.22)',
    gridLabel: '#5C503C',
    waterFill: '#A7C6D9',
    waterStroke: '#4D80A1',
    river: '#4A89B0',
    riverBank: '#84B1CC',
    mountainBase: '#D5C5A3',
    mountainMid: '#C2AD82',
    mountainPeak: '#A68E63',
    contour: 'rgba(115, 86, 51, 0.52)',
    forestFill: 'rgba(134, 168, 114, 0.55)',
    forestStroke: 'rgba(84, 117, 68, 0.65)',
    road: '#C9975B',
    railway: '#3B352D',
    cityFill: '#8C6D52',
    cityStroke: '#2E261E',
    label: '#2A231A',
  },
  topo_night: {
    bg: '#101926',
    grid: 'rgba(148, 163, 184, 0.16)',
    gridLabel: '#64748B',
    waterFill: 'rgba(14, 116, 144, 0.38)',
    waterStroke: 'rgba(56, 189, 248, 0.55)',
    river: '#38BDF8',
    riverBank: 'rgba(56, 189, 248, 0.35)',
    mountainBase: 'rgba(71, 85, 105, 0.32)',
    mountainMid: 'rgba(100, 116, 139, 0.35)',
    mountainPeak: 'rgba(148, 163, 184, 0.38)',
    contour: 'rgba(148, 163, 184, 0.28)',
    forestFill: 'rgba(21, 128, 61, 0.28)',
    forestStroke: 'rgba(74, 222, 128, 0.38)',
    road: '#94A3B8',
    railway: '#CBD5E1',
    cityFill: '#EAB308',
    cityStroke: '#FEF08A',
    label: '#E2E8F0',
  },
};

function scalePolygon(pts: Point2D[], factor: number): Point2D[] {
  const cx = pts.reduce((s, p) => s + p[0], 0) / Math.max(1, pts.length);
  const cy = pts.reduce((s, p) => s + p[1], 0) / Math.max(1, pts.length);
  return pts.map(([x, y]) => [cx + (x - cx) * factor, cy + (y - cy) * factor]);
}

function buildSovietScallopedPath(pts: Point2D[], facing: 1 | -1 = 1): string {
  if (pts.length < 2) return '';
  let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
  const step = 3;
  for (let i = 0; i < pts.length - step; i += step) {
    const a = pts[i];
    const b = pts[Math.min(pts.length - 1, i + step)];
    const mx = (a[0] + b[0]) / 2;
    const my = (a[1] + b[1]) / 2;
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const len = Math.max(1, Math.hypot(dx, dy));
    const nx = (-dy / len) * 9 * facing;
    const ny = (dx / len) * 9 * facing;
    d += ` Q ${(mx + nx).toFixed(1)} ${(my + ny).toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
  }
  return d;
}

export const MapLayer: React.FC<MapLayerProps> = ({
  width,
  height,
  mapTheme,
  basemapImage,
  gridStyle,
  scaleKm = 40,
  zones,
  terrain,
  frontlines,
  beatF,
  impact,
}) => {
  const pal = PALETTES[mapTheme];

  const renderGrid = () => {
    if (gridStyle === 'none') return null;
    if (gridStyle === 'hex') {
      const r = 34;
      const dx = r * 1.5;
      const dy = r * Math.sqrt(3);
      const hexes: React.ReactNode[] = [];
      for (let col = 0; col * dx < width + r; col++) {
        for (let row = 0; row * dy < height + dy; row++) {
          const cx = col * dx;
          const cy = row * dy + (col % 2 === 1 ? dy / 2 : 0);
          const pts = Array.from({ length: 6 }, (_, k) => {
            const ang = (Math.PI / 3) * k;
            return `${(cx + r * Math.cos(ang)).toFixed(1)},${(cy + r * Math.sin(ang)).toFixed(1)}`;
          }).join(' ');
          hexes.push(<polygon key={`h-${col}-${row}`} points={pts} fill="none" stroke={pal.grid} strokeWidth={1} />);
        }
      }
      return <g>{hexes}</g>;
    }
    const step = gridStyle === 'latlon' ? 100 : 75;
    const els: React.ReactNode[] = [];
    for (let i = 1; i * step < width; i++) {
      const x = i * step;
      els.push(
        <g key={`gx-${i}`}>
          <line x1={x} y1={0} x2={x} y2={height} stroke={pal.grid} strokeWidth={1} strokeDasharray={gridStyle === 'latlon' ? '6 5' : undefined} />
          <text x={x + 4} y={14} fill={pal.gridLabel} fontSize={10} fontWeight={700}>
            {`${34 + i}°E`}
          </text>
        </g>
      );
    }
    for (let j = 1; j * step < height; j++) {
      const y = j * step;
      els.push(
        <g key={`gy-${j}`}>
          <line x1={0} y1={y} x2={width} y2={y} stroke={pal.grid} strokeWidth={1} strokeDasharray={gridStyle === 'latlon' ? '6 5' : undefined} />
          <text x={6} y={y - 4} fill={pal.gridLabel} fontSize={10} fontWeight={700}>
            {`${54 - j}°N`}
          </text>
        </g>
      );
    }
    return <g>{els}</g>;
  };

  return (
    <g>
      {/* Realistic Topographic Paper / Night Base */}
      <rect x={0} y={0} width={width} height={height} fill={pal.bg} />
      {basemapImage ? (
        <image href={staticFile(basemapImage)} x={0} y={0} width={width} height={height} preserveAspectRatio="xMidYMid slice" opacity={0.92} />
      ) : null}

      {/* Terrain Relief: Mountains (multi-contour), Forests, Water, Rivers, Railways, Roads, Cities */}
      {terrain.map((t) => {
        if (t.kind === 'mountain') {
          const p1 = sampleSmoothPath([...t.points, t.points[0]], 8);
          const p2 = sampleSmoothPath([...scalePolygon(t.points, 0.72), scalePolygon(t.points, 0.72)[0]], 8);
          const p3 = sampleSmoothPath([...scalePolygon(t.points, 0.44), scalePolygon(t.points, 0.44)[0]], 8);
          const cx = t.points.reduce((s, p) => s + p[0], 0) / Math.max(1, t.points.length);
          const cy = t.points.reduce((s, p) => s + p[1], 0) / Math.max(1, t.points.length);
          return (
            <g key={t.id}>
              <path d={pointsToSvgPath(p1, true)} fill={pal.mountainBase} stroke={pal.contour} strokeWidth={1.2} />
              <path d={pointsToSvgPath(p2, true)} fill={pal.mountainMid} stroke={pal.contour} strokeWidth={1.1} />
              <path d={pointsToSvgPath(p3, true)} fill={pal.mountainPeak} stroke={pal.contour} strokeWidth={1} />
              {t.label ? (
                <text x={cx} y={cy} fill={pal.label} fontSize={11} fontWeight={700} textAnchor="middle" opacity={0.8}>
                  ▲ {t.label}
                </text>
              ) : null}
            </g>
          );
        }
        if (t.kind === 'forest') {
          const smooth = sampleSmoothPath([...t.points, t.points[0]], 6);
          return <path key={t.id} d={pointsToSvgPath(smooth, true)} fill={pal.forestFill} stroke={pal.forestStroke} strokeWidth={1.2} strokeDasharray="3 2" />;
        }
        if (t.kind === 'water') {
          const smooth = sampleSmoothPath([...t.points, t.points[0]], 8);
          return <path key={t.id} d={pointsToSvgPath(smooth, true)} fill={pal.waterFill} stroke={pal.waterStroke} strokeWidth={2} />;
        }
        if (t.kind === 'river') {
          const smooth = sampleSmoothPath(t.points, 14);
          const d = pointsToSvgPath(smooth, false);
          return (
            <g key={t.id}>
              <path d={d} fill="none" stroke={pal.riverBank} strokeWidth={(t.elevation ?? 7) + 4} strokeLinecap="round" strokeLinejoin="round" />
              <path d={d} fill="none" stroke={pal.river} strokeWidth={t.elevation ?? 7} strokeLinecap="round" strokeLinejoin="round" />
            </g>
          );
        }
        if (t.kind === 'railway') {
          const smooth = sampleSmoothPath(t.points, 12);
          const d = pointsToSvgPath(smooth, false);
          return (
            <g key={t.id}>
              <path d={d} fill="none" stroke={pal.railway} strokeWidth={2.5} />
              <path d={d} fill="none" stroke={pal.bg} strokeWidth={1.5} strokeDasharray="6 6" />
            </g>
          );
        }
        if (t.kind === 'road') {
          const smooth = sampleSmoothPath(t.points, 12);
          return <path key={t.id} d={pointsToSvgPath(smooth, false)} fill="none" stroke={pal.road} strokeWidth={2.4} strokeLinecap="round" />;
        }
        if (t.kind === 'city' || t.kind === 'fortress') {
          const [cx, cy] = t.points[0] || [0, 0];
          return (
            <g key={t.id}>
              {t.kind === 'fortress' ? (
                <polygon points={`${cx},${cy - 11} ${cx + 11},${cy} ${cx},${cy + 11} ${cx - 11},${cy}`} fill={pal.cityFill} stroke={pal.cityStroke} strokeWidth={2} />
              ) : (
                <g>
                  <rect x={cx - 7} y={cy - 5} width={14} height={10} fill={pal.cityFill} stroke={pal.cityStroke} strokeWidth={1.5} />
                  <circle cx={cx} cy={cy} r={2.2} fill={pal.cityStroke} />
                </g>
              )}
              {t.label ? (
                <text x={cx} y={cy + 22} fill={pal.label} fontSize={13} fontWeight={800} textAnchor="middle">
                  {t.label}
                </text>
              ) : null}
            </g>
          );
        }
        return null;
      })}

      {/* Coordinate Grid Overlay */}
      {renderGrid()}

      {/* Control Zones & Soviet Assembly Areas */}
      {zones.map((z) => {
        const cx = z.points.reduce((s, p) => s + p[0], 0) / Math.max(1, z.points.length);
        const cy = z.points.reduce((s, p) => s + p[1], 0) / Math.max(1, z.points.length);
        const smooth = z.isAssemblyArea ? sampleSmoothPath([...z.points, z.points[0]], 8) : z.points;
        return (
          <g key={z.id}>
            <path
              d={pointsToSvgPath(smooth, true)}
              fill={z.color}
              fillOpacity={z.opacity ?? 0.14}
              stroke={z.color}
              strokeOpacity={0.65}
              strokeWidth={z.isAssemblyArea ? 2.4 : 1.5}
              strokeDasharray={z.isAssemblyArea ? undefined : '8 5'}
            />
            {z.label ? (
              <text x={cx} y={cy} fill={z.color} fontSize={14} fontWeight={900} textAnchor="middle" letterSpacing={2}>
                {z.label}
              </text>
            ) : null}
          </g>
        );
      })}

      {/* Soviet Scalloped / Solid / Dashed Frontlines */}
      {frontlines.map((fl) => {
        const sb = fl.startBeat ?? 1;
        const eb = fl.endBeat ?? sb + 1.5;
        const prog = easeOutCubic(clamp((beatF - sb) / Math.max(0.1, eb - sb)));
        if (prog <= 0.01) return null;
        const smooth = sampleSmoothPath(fl.points, 14);
        const { sliced } = slicePolyline(smooth, prog);
        const d = fl.style === 'scalloped' ? buildSovietScallopedPath(sliced, fl.facing ?? 1) : pointsToSvgPath(sliced, false);
        return (
          <path
            key={fl.id}
            d={d}
            fill="none"
            stroke={fl.color}
            strokeWidth={3.2 + impact * 1.2}
            strokeDasharray={fl.style === 'dashed' ? '10 6' : undefined}
            strokeLinecap="round"
            opacity={0.92}
          />
        );
      })}

      {/* Cartographic Scale Bar & North Arrow (bottom-left) */}
      <g transform={`translate(18, ${height - 30})`}>
        <rect x={-6} y={-14} width={142} height={28} rx={4} fill="rgba(15,23,42,0.72)" />
        <rect x={0} y={-2} width={45} height={5} fill="#F8FAFC" />
        <rect x={45} y={-2} width={45} height={5} fill="#64748B" />
        <text x={0} y={-5} fill="#E2E8F0" fontSize={9} fontWeight={700}>0</text>
        <text x={45} y={-5} fill="#E2E8F0" fontSize={9} fontWeight={700} textAnchor="middle">{Math.round(scaleKm / 2)}</text>
        <text x={94} y={-5} fill="#E2E8F0" fontSize={9} fontWeight={700}>{scaleKm} km</text>
        <g transform="translate(122, -1)">
          <polygon points="0,-9 4,6 0,3 -4,6" fill="#FACC15" />
          <text x={0} y={-10} fill="#FACC15" fontSize={8} fontWeight={900} textAnchor="middle">N</text>
        </g>
      </g>
    </g>
  );
};
