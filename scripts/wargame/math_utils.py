"""Pure geometry helpers for smooth tactical paths, tapered Soviet arrows, and contours."""
import math
from typing import List, Tuple

Point2D = Tuple[float, float]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    c = clamp(t)
    return 1.0 - (1.0 - c) ** 3


def sample_smooth_path(points: List[Point2D], samples_per_seg: int = 18) -> List[Point2D]:
    if len(points) <= 1:
        return list(points)
    if len(points) == 2:
        return [
            (lerp(points[0][0], points[1][0], i / samples_per_seg),
             lerp(points[0][1], points[1][1], i / samples_per_seg))
            for i in range(samples_per_seg + 1)
        ]
    out: List[Point2D] = []
    n = len(points)
    for i in range(n - 1):
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(n - 1, i + 2)]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(tuple(points[-1]))
    return out


def slice_polyline(pts: List[Point2D], progress: float):
    p = clamp(progress)
    if not pts:
        return [], (0.0, 0.0), 0.0
    if len(pts) == 1 or p <= 0.0:
        return [pts[0]], pts[0], 0.0

    seg_lens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(seg_lens)
    if total < 1e-4:
        return [pts[0]], pts[0], 0.0

    target = total * p
    sliced = [pts[0]]
    acc = 0.0
    tip = pts[-1]
    angle = 0.0
    for i, slen in enumerate(seg_lens):
        if acc + slen <= target:
            sliced.append(pts[i + 1])
            acc += slen
            tip = pts[i + 1]
            angle = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
        else:
            rem = (target - acc) / max(1e-5, slen)
            tip = (lerp(pts[i][0], pts[i + 1][0], rem), lerp(pts[i][1], pts[i + 1][1], rem))
            sliced.append(tip)
            angle = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            break
    return sliced, tip, angle


def build_tapered_ribbon(pts: List[Point2D], tail_hw: float, head_hw: float) -> List[Point2D]:
    if len(pts) < 2:
        return []
    left, right = [], []
    n = len(pts)
    for i in range(n):
        prev = pts[max(0, i - 1)]
        nxt = pts[min(n - 1, i + 1)]
        dx, dy = nxt[0] - prev[0], nxt[1] - prev[1]
        length = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / length, dx / length
        hw = lerp(tail_hw, head_hw, i / max(1, n - 1))
        left.append((pts[i][0] + nx * hw, pts[i][1] + ny * hw))
        right.append((pts[i][0] - nx * hw, pts[i][1] - ny * hw))
    return left + list(reversed(right))


def scale_polygon(pts: List[Point2D], factor: float) -> List[Point2D]:
    if not pts:
        return []
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return [(cx + (x - cx) * factor, cy + (y - cy) * factor) for x, y in pts]
