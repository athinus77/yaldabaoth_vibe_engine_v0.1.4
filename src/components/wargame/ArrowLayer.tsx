import React from 'react';
import { Point2D, TacticalArrow } from '../../types/wargame';
import { clamp, easeOutCubic, lerp, pointsToSvgPath, sampleSmoothPath, slicePolyline } from '../../utils/wargameMath';

interface ArrowLayerProps {
  arrows: TacticalArrow[];
  beatF: number;
  impact: number;
  frame: number;
}

/**
 * Build authentic Soviet operational tapered ribbon polygon along a curved path:
 * narrow tail expanding smoothly toward the spearhead.
 */
function buildSovietTaperedRibbon(pts: Point2D[], tailHalfW: number, headHalfW: number): string {
  if (pts.length < 2) return '';
  const leftSide: Point2D[] = [];
  const rightSide: Point2D[] = [];
  const n = pts.length;
  for (let i = 0; i < n; i++) {
    const prev = pts[Math.max(0, i - 1)];
    const next = pts[Math.min(n - 1, i + 1)];
    const dx = next[0] - prev[0];
    const dy = next[1] - prev[1];
    const len = Math.max(1e-4, Math.hypot(dx, dy));
    const nx = -dy / len;
    const ny = dx / len;
    const u = i / Math.max(1, n - 1);
    const hw = lerp(tailHalfW, headHalfW, u);
    leftSide.push([pts[i][0] + nx * hw, pts[i][1] + ny * hw]);
    rightSide.push([pts[i][0] - nx * hw, pts[i][1] - ny * hw]);
  }
  const poly = [...leftSide, ...rightSide.reverse()];
  return pointsToSvgPath(poly, true);
}

export const ArrowLayer: React.FC<ArrowLayerProps> = ({ arrows, beatF, impact, frame }) => {
  return (
    <g>
      {arrows.map((arrow) => {
        const prog = easeOutCubic(clamp((beatF - arrow.startBeat) / Math.max(0.1, arrow.endBeat - arrow.startBeat)));
        if (prog <= 0.01) return null;

        const sampled = sampleSmoothPath(arrow.points, 22);
        const { sliced, tip, angle } = slicePolyline(sampled, prog);
        const d = pointsToSvgPath(sliced, false);
        const baseW = arrow.width ?? (arrow.kind === 'attack' ? 14 : arrow.kind === 'flank' ? 11 : 6);
        const deg = (angle * 180) / Math.PI;
        const headSize = baseW * 1.55 + impact * 2.5;
        const mid = sliced[Math.floor(sliced.length * 0.52)] || tip;
        const isSovietTapered = arrow.kind === 'attack' || arrow.kind === 'flank' || arrow.kind === 'counterattack';

        return (
          <g key={arrow.id}>
            {isSovietTapered ? (
              <>
                {/* Classic Soviet tapered operational strike arrow with crisp ink outline */}
                <path
                  d={buildSovietTaperedRibbon(sliced, baseW * 0.28, baseW * 0.62)}
                  fill={arrow.color}
                  fillOpacity={0.86}
                  stroke="#1E1B18"
                  strokeWidth={1.6}
                  strokeLinejoin="round"
                />
                {/* Inner staff-map center spine */}
                <path
                  d={d}
                  fill="none"
                  stroke="#FFFFFF"
                  strokeWidth={1.4}
                  strokeOpacity={0.35 + impact * 0.35}
                />
              </>
            ) : (
              <path
                d={d}
                fill="none"
                stroke={arrow.color}
                strokeWidth={baseW}
                strokeDasharray={
                  arrow.kind === 'feint'
                    ? '12 7'
                    : arrow.kind === 'retreat'
                      ? '7 5'
                      : arrow.kind === 'supply'
                        ? '4 9'
                        : undefined
                }
                strokeDashoffset={arrow.kind === 'supply' ? -frame * 1.4 : 0}
                strokeLinecap="round"
                opacity={arrow.kind === 'feint' ? 0.85 : 0.95}
              />
            )}

            {/* Spearhead or Soviet defense blocker */}
            <g transform={`translate(${tip[0].toFixed(1)}, ${tip[1].toFixed(1)}) rotate(${deg.toFixed(1)})`}>
              {arrow.kind === 'defense' ? (
                <line x1={0} y1={-headSize} x2={0} y2={headSize} stroke={arrow.color} strokeWidth={baseW + 1} strokeLinecap="round" />
              ) : (
                <polygon
                  points={`${headSize * 0.9},0 ${-headSize * 0.55},${-headSize * 0.72} ${-headSize * 0.25},0 ${-headSize * 0.55},${headSize * 0.72}`}
                  fill={arrow.kind === 'retreat' || arrow.kind === 'feint' ? '#E8DEC8' : arrow.color}
                  stroke="#1E1B18"
                  strokeWidth={1.6}
                />
              )}
            </g>

            {/* Operational arrow designation tag */}
            {arrow.label && prog > 0.45 ? (
              <g transform={`translate(${mid[0].toFixed(1)}, ${(mid[1] - 18).toFixed(1)})`}>
                <rect x={-52} y={-11} width={104} height={21} rx={3} fill="rgba(24,20,16,0.88)" stroke={arrow.color} strokeWidth={1.2} />
                <text x={0} y={4} fill="#F8FAFC" fontSize={11} fontWeight={800} textAnchor="middle">
                  {arrow.label}
                </text>
              </g>
            ) : null}
          </g>
        );
      })}
    </g>
  );
};
