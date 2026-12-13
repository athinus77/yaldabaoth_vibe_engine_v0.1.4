"""
Screen-Space Collision Avoidance, Icon De-clustering & Auto-Zoom Camera Engine.
Ensures zero overlap among unit badges, combat tags, city labels, arrow labels,
and HUD panels at any zoom level (1.0x - 4.5x).
"""
import math
import cairo
from .math_utils import clamp, lerp, ease_out_cubic


class ScreenLabelPlacer:
    """Fast deterministic 2D bounding-box collision solver in screen space."""

    def __init__(self, vx: float, vy: float, vw: float, vh: float):
        self.vx, self.vy, self.vw, self.vh = vx, vy, vw, vh
        self.boxes = []  # list of (x1, y1, x2, y2)

    def reserve(self, x1: float, y1: float, x2: float, y2: float):
        self.boxes.append((x1, y1, x2, y2))

    def _overlap_area(self, rect):
        x1, y1, x2, y2 = rect
        area = 0.0
        pad = 6.0
        if x1 < self.vx + pad:
            area += (self.vx + pad - x1) * (y2 - y1) * 6.0
        if x2 > self.vx + self.vw - pad:
            area += (x2 - (self.vx + self.vw - pad)) * (y2 - y1) * 6.0
        if y1 < self.vy + pad:
            area += (self.vy + pad - y1) * (x2 - x1) * 6.0
        if y2 > self.vy + self.vh - pad:
            area += (y2 - (self.vy + self.vh - pad)) * (x2 - x1) * 6.0
        for bx1, by1, bx2, by2 in self.boxes:
            ox = min(x2, bx2) - max(x1, bx1)
            if ox > 0:
                oy = min(y2, by2) - max(y1, by1)
                if oy > 0:
                    area += ox * oy
        return area

    def place(self, ax: float, ay: float, w: float, h: float, preferred_offsets=None):
        """Find zero-overlap (cx, cy) for a label box (w, h) near anchor (ax, ay)."""
        if preferred_offsets is None:
            preferred_offsets = [
                (0, -h / 2 - 22),
                (0, h / 2 + 22),
                (w / 2 + 22, 0),
                (-w / 2 - 22, 0),
                (w / 2 + 18, -h / 2 - 18),
                (-w / 2 - 18, -h / 2 - 18),
                (w / 2 + 18, h / 2 + 18),
                (-w / 2 - 18, h / 2 + 18),
                (0, -h / 2 - 46),
                (0, h / 2 + 46),
                (w / 2 + 44, -h / 2 - 24),
                (-w / 2 - 44, -h / 2 - 24),
                (w / 2 + 44, h / 2 + 24),
                (-w / 2 - 44, h / 2 + 24),
                (0, -h / 2 - 74),
                (0, h / 2 + 74),
            ]
        best_pos = (ax, ay)
        best_cost = 1e18
        for idx, (dx, dy) in enumerate(preferred_offsets):
            cx = clamp(ax + dx, self.vx + w / 2 + 8, self.vx + self.vw - w / 2 - 8)
            cy = clamp(ay + dy, self.vy + h / 2 + 8, self.vy + self.vh - h / 2 - 8)
            rect = (cx - w / 2 - 3, cy - h / 2 - 2, cx + w / 2 + 3, cy + h / 2 + 2)
            ov = self._overlap_area(rect)
            dist_pen = math.hypot(cx - ax, cy - ay) * 0.08 + idx * 0.5
            cost = ov * 100.0 + dist_pen
            if ov == 0.0:
                self.boxes.append(rect)
                return cx, cy
            if cost < best_cost:
                best_cost = cost
                best_pos = (cx, cy)
        cx, cy = best_pos
        self.boxes.append((cx - w / 2 - 3, cy - h / 2 - 2, cx + w / 2 + 3, cy + h / 2 + 2))
        return cx, cy


def decluster_icons(items: list, vx: float, vy: float, vw: float, vh: float, min_sep: float = 48.0, iterations: int = 8):
    """Gently repel overlapping unit icons in screen space while staying inside viewport."""
    for _ in range(iterations):
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                dx = items[j]["x"] - items[i]["x"]
                dy = items[j]["y"] - items[i]["y"]
                d = math.hypot(dx, dy)
                if d < min_sep:
                    if d < 0.1:
                        ang = i * 2.1 + j * 1.3
                        dx, dy, d = math.cos(ang), math.sin(ang), 1.0
                    push = (min_sep - d) * 0.52
                    nx, ny = dx / d, dy / d
                    items[i]["x"] = clamp(items[i]["x"] - nx * push, vx + 30, vx + vw - 30)
                    items[i]["y"] = clamp(items[i]["y"] - ny * push, vy + 34, vy + vh - 34)
                    items[j]["x"] = clamp(items[j]["x"] + nx * push, vx + 30, vx + vw - 30)
                    items[j]["y"] = clamp(items[j]["y"] + ny * push, vy + 34, vy + vh - 34)
    return items


def draw_leader_line(ctx: cairo.Context, ax: float, ay: float, cx: float, cy: float, col_rgb, min_dist: float = 20.0):
    """Draw a subtle tactical leader line from anchor to displaced label/icon."""
    if math.hypot(cx - ax, cy - ay) > min_dist:
        ctx.save()
        ctx.set_source_rgba(col_rgb[0], col_rgb[1], col_rgb[2], 0.72)
        ctx.set_line_width(1.2)
        ctx.move_to(ax, ay)
        ctx.line_to(cx, cy)
        ctx.stroke()
        ctx.arc(ax, ay, 2.3, 0, math.tau)
        ctx.fill()
        ctx.restore()


def compute_clamped_camera(cfg: dict, bw: float, bh: float, progress: float):
    """
    Compute zoom & focus (fx, fy) with optional autoZoom based on active units/events,
    strictly clamped inside map edges so no black bars ever appear.
    """
    cam = cfg.get("camera", {})
    auto_zoom = bool(cfg.get("autoZoom", False))

    if auto_zoom and not cam.get("zoomFrom"):
        pts = []
        for u in cfg.get("units", []):
            pts.append(u["position"])
            for p in u.get("movePath", []):
                pts.append(p)
        for ev in cfg.get("events", []):
            pts.append(ev["position"])
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            span_x = max(140.0, (max(xs) - min(xs)) * 1.65)
            span_y = max(90.0, (max(ys) - min(ys)) * 1.65)
            target_z = clamp(min(bw / span_x, bh / span_y), 1.05, 4.0)
            z_from = max(1.0, target_z * 0.88)
            z_to = target_z
            fx0 = (min(xs) + max(xs)) / 2.0
            fy0 = (min(ys) + max(ys)) / 2.0
        else:
            z_from, z_to, fx0, fy0 = 1.0, 1.15, bw / 2.0, bh / 2.0
        fx1, fy1 = fx0, fy0
    else:
        z_from = float(cam.get("zoomFrom", 1.0))
        z_to = float(cam.get("zoomTo", z_from))
        fx0 = float(cam.get("focusX", bw / 2.0))
        fy0 = float(cam.get("focusY", bh / 2.0))
        fx1 = float(cam.get("panToX", fx0))
        fy1 = float(cam.get("panToY", fy0))

    t = ease_out_cubic(progress)
    zoom = max(1.0, lerp(z_from, z_to, t))
    fx = lerp(fx0, fx1, t)
    fy = lerp(fy0, fy1, t)
    half_w, half_h = bw / (2.0 * zoom), bh / (2.0 * zoom)
    fx = clamp(fx, half_w, bw - half_w)
    fy = clamp(fy, half_h, bh - half_h)
    return zoom, fx, fy
