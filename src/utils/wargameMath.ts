import { Point2D } from '../types/wargame';

export const clamp = (v: number, lo = 0, hi = 1): number =>
  Math.max(lo, Math.min(hi, v));

export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;

export const easeOutCubic = (t: number): number => {
  const c = clamp(t);
  return 1 - Math.pow(1 - c, 3);
};

/** Continuous 1-indexed beat float matching script beat numbering. */
export function getContinuousBeat(
  frame: number,
  localBeatFrames: number[],
  durationInFrames: number
): number {
  const n = localBeatFrames.length;
  if (n === 0) return 1;
  let idx = 0;
  for (let i = 0; i < n; i++) {
    if (frame >= localBeatFrames[i]) idx = i;
    else break;
  }
  const cur = localBeatFrames[idx] ?? 0;
  const nxt = idx + 1 < n ? localBeatFrames[idx + 1] : durationInFrames;
  const frac = clamp((frame - cur) / Math.max(1, nxt - cur));
  return idx + 1 + frac;
}

/** Sample a smooth curve (Catmull-Rom / quadratic) through 2+ control points. */
export function sampleSmoothPath(points: Point2D[], samplesPerSeg = 18): Point2D[] {
  if (points.length <= 1) return points;
  if (points.length === 2) {
    const out: Point2D[] = [];
    for (let i = 0; i <= samplesPerSeg; i++) {
      const t = i / samplesPerSeg;
      out.push([lerp(points[0][0], points[1][0], t), lerp(points[0][1], points[1][1], t)]);
    }
    return out;
  }
  const out: Point2D[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[Math.max(0, i - 1)];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[Math.min(points.length - 1, i + 2)];
    for (let s = 0; s < samplesPerSeg; s++) {
      const t = s / samplesPerSeg;
      const t2 = t * t;
      const t3 = t2 * t;
      const x =
        0.5 *
        (2 * p1[0] +
          (-p0[0] + p2[0]) * t +
          (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
          (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3);
      const y =
        0.5 *
        (2 * p1[1] +
          (-p0[1] + p2[1]) * t +
          (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
          (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3);
      out.push([x, y]);
    }
  }
  out.push(points[points.length - 1]);
  return out;
}

/** Slice a sampled polyline to [0..progress] and return sliced points + end tip + tangent angle (rad). */
export function slicePolyline(
  pts: Point2D[],
  progress: number
): { sliced: Point2D[]; tip: Point2D; angle: number } {
  const p = clamp(progress);
  if (pts.length === 0) return { sliced: [], tip: [0, 0], angle: 0 };
  if (pts.length === 1 || p <= 0) return { sliced: [pts[0]], tip: pts[0], angle: 0 };

  const segLens: number[] = [];
  let total = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const d = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
    segLens.push(d);
    total += d;
  }
  if (total < 1e-4) return { sliced: [pts[0]], tip: pts[0], angle: 0 };

  const target = total * p;
  const sliced: Point2D[] = [pts[0]];
  let acc = 0;
  let tip: Point2D = pts[pts.length - 1];
  let angle = 0;

  for (let i = 0; i < segLens.length; i++) {
    const len = segLens[i];
    if (acc + len <= target) {
      sliced.push(pts[i + 1]);
      acc += len;
      tip = pts[i + 1];
      angle = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]);
    } else {
      const rem = (target - acc) / Math.max(1e-5, len);
      tip = [lerp(pts[i][0], pts[i + 1][0], rem), lerp(pts[i][1], pts[i + 1][1], rem)];
      sliced.push(tip);
      angle = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]);
      break;
    }
  }
  return { sliced, tip, angle };
}

export function pointsToSvgPath(pts: Point2D[], closed = false): string {
  if (pts.length === 0) return '';
  const cmds = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`);
  if (closed) cmds.push('Z');
  return cmds.join(' ');
}

export const FACTION_COLORS: Record<string, string> = {
  blue: '#38BDF8',
  red: '#EF4444',
  gold: '#FACC15',
  green: '#34D399',
  neutral: '#94A3B8',
};
