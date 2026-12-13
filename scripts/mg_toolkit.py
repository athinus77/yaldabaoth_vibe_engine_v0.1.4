#!/usr/bin/env python3
"""
Core Motion Graphics Toolkit for Vibe Beat Sync (PyCairo + PIL).
Provides spring/interpolate easing, Chinese text surface caching,
procedural vector primitives, camera choreography, and transition effects.
"""
import math
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
CX, CY = W / 2.0, H / 2.0

import sys as _sys
from pathlib import Path as _Path
_ENG_ROOT = str(_Path(__file__).resolve().parents[1])
if _ENG_ROOT not in _sys.path:
    _sys.path.insert(0, _ENG_ROOT)
from engine.fonts import resolve_cjk_font as _resolve_cjk_font, load_cjk_font as _load_cjk_font

FONT_SANS_BOLD = _resolve_cjk_font(bold=True, serif=False)
FONT_SANS_REG = _resolve_cjk_font(bold=False, serif=False)
FONT_SERIF_BOLD = _resolve_cjk_font(bold=True, serif=True)

_FONT_CACHE = {}
_TEXT_SURF_CACHE = {}


def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = _load_cjk_font(size=size, bold=True, explicit_path=path or "")
    return _FONT_CACHE[key]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t: float) -> float:
    t = clamp(t)
    return t ** 3


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def spring_val(t: float, stiffness: float = 12.0, damping: float = 4.5) -> float:
    """Critically/under-damped spring from 0 to 1 for t >= 0."""
    if t <= 0.0:
        return 0.0
    if t >= 1.5:
        return 1.0
    return 1.0 - math.exp(-damping * t) * math.cos(stiffness * t)


def beat_progress(beat_f: float, start_beat: float, end_beat: float) -> float:
    """Map 1-indexed continuous beat_f to [0, 1] between start_beat and end_beat."""
    if end_beat <= start_beat:
        return 1.0 if beat_f >= start_beat else 0.0
    return clamp((beat_f - start_beat) / (end_beat - start_beat))


def hex_to_rgb(hex_color: str):
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.22, 0.74, 0.97)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def hex_to_rgba255(hex_color: str, alpha: int = 255):
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (56, 189, 248, alpha)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def make_text_surface(
    text: str,
    font_size: int = 44,
    color=(248, 250, 252, 255),
    font_path: str = FONT_SANS_BOLD,
    glow_color=None,
    glow_radius: int = 0,
    max_width: int = 1100,
):
    """Render crisp Chinese/Latin text to a cached Cairo ImageSurface (ARGB32 premultiplied)."""
    key = (text, font_size, color, font_path, glow_color, glow_radius, max_width)
    if key in _TEXT_SURF_CACHE:
        return _TEXT_SURF_CACHE[key]

    font = get_font(font_path, font_size)
    # Measure
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), text, font=font)
    tw = max(4, bbox[2] - bbox[0])
    th = max(4, bbox[3] - bbox[1])

    # Shrink font if wider than max_width
    if tw > max_width and font_size > 14:
        new_sz = max(14, int(font_size * max_width / tw))
        font = get_font(font_path, new_sz)
        bbox = d.textbbox((0, 0), text, font=font)
        tw = max(4, bbox[2] - bbox[0])
        th = max(4, bbox[3] - bbox[1])

    pad = max(10, glow_radius * 2 + 6)
    iw, ih = tw + pad * 2, th + pad * 2
    img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))

    if glow_color is not None and glow_radius > 0:
        g_img = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g_img)
        gd.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=glow_color)
        g_img = g_img.filter(ImageFilter.GaussianBlur(glow_radius))
        img = Image.alpha_composite(img, g_img)

    draw = ImageDraw.Draw(img)
    draw.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=color)

    # Convert RGBA -> premultiplied BGRA for Cairo ARGB32 (little-endian)
    arr = np.array(img, dtype=np.uint8)
    a = arr[:, :, 3:4].astype(np.float32) / 255.0
    bgra = np.empty_like(arr)
    bgra[:, :, 0] = (arr[:, :, 2] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 1] = (arr[:, :, 1] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 2] = (arr[:, :, 0] * a[:, :, 0]).astype(np.uint8)
    bgra[:, :, 3] = arr[:, :, 3]
    buf = bytearray(bgra.tobytes())
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, iw, ih, iw * 4)
    # Keep buffer alive by storing tuple
    res = (surf, iw, ih, buf)
    if len(_TEXT_SURF_CACHE) > 600:
        _TEXT_SURF_CACHE.clear()
    _TEXT_SURF_CACHE[key] = res
    return res


def draw_text_centered(
    ctx: cairo.Context,
    text: str,
    x: float,
    y: float,
    font_size: int = 40,
    color=(248, 250, 252, 255),
    font_path: str = FONT_SANS_BOLD,
    alpha: float = 1.0,
    scale: float = 1.0,
    glow_color=None,
    glow_radius: int = 0,
    align: str = "center",
    max_width: int = 1100,
):
    if alpha <= 0.01 or scale <= 0.01 or not text:
        return
    surf, iw, ih, _ = make_text_surface(
        text, font_size, color, font_path, glow_color, glow_radius, max_width
    )
    ctx.save()
    ctx.translate(x, y)
    if scale != 1.0:
        ctx.scale(scale, scale)
    if align == "center":
        ctx.set_source_surface(surf, -iw / 2.0, -ih / 2.0)
    elif align == "left":
        ctx.set_source_surface(surf, 0.0, -ih / 2.0)
    else:
        ctx.set_source_surface(surf, -iw, -ih / 2.0)
    ctx.paint_with_alpha(clamp(alpha))
    ctx.restore()


# ==========================================
# Vector Drawing Primitives
# ==========================================

def draw_glow_circle(ctx: cairo.Context, x: float, y: float, r: float, rgb, alpha: float = 0.8, core_ratio: float = 0.25):
    if r <= 0.5 or alpha <= 0.005:
        return
    pat = cairo.RadialGradient(x, y, r * core_ratio, x, y, r)
    pat.add_color_stop_rgba(0.0, rgb[0], rgb[1], rgb[2], clamp(alpha))
    pat.add_color_stop_rgba(0.45, rgb[0], rgb[1], rgb[2], clamp(alpha * 0.45))
    pat.add_color_stop_rgba(1.0, rgb[0], rgb[1], rgb[2], 0.0)
    ctx.set_source(pat)
    ctx.arc(x, y, r, 0, math.tau)
    ctx.fill()


def draw_ring(ctx: cairo.Context, x: float, y: float, r: float, rgb, alpha: float = 0.8, lw: float = 2.0, dash=None):
    if r <= 0.5 or alpha <= 0.005:
        return
    ctx.save()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    ctx.set_line_width(lw)
    if dash:
        ctx.set_dash(dash)
    ctx.arc(x, y, r, 0, math.tau)
    ctx.stroke()
    ctx.restore()


def draw_stroke_polyline(ctx: cairo.Context, pts, progress: float, rgb, alpha: float = 1.0, lw: float = 2.5, closed: bool = False):
    """SVG strokeDashoffset-style progressive drawing of a polyline or polygon."""
    if len(pts) < 2 or progress <= 0.001 or alpha <= 0.005:
        return
    segs = list(zip(pts[:-1], pts[1:]))
    if closed:
        segs.append((pts[-1], pts[0]))
    lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
    total = sum(lengths)
    if total <= 1e-6:
        return
    target = total * clamp(progress)
    ctx.save()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    acc = 0.0
    ctx.move_to(segs[0][0][0], segs[0][0][1])
    for (a, b), slen in zip(segs, lengths):
        if acc + slen <= target:
            ctx.line_to(b[0], b[1])
            acc += slen
        else:
            rem = (target - acc) / max(1e-6, slen)
            ctx.line_to(lerp(a[0], b[0], rem), lerp(a[1], b[1], rem))
            break
    ctx.stroke()
    ctx.restore()


def polygon_points(cx: float, cy: float, r: float, sides: int, rot: float = -math.pi / 2):
    return [(cx + r * math.cos(rot + i * math.tau / sides), cy + r * math.sin(rot + i * math.tau / sides)) for i in range(sides)]


def draw_star(ctx: cairo.Context, cx: float, cy: float, r_out: float, r_in: float, points: int, rot: float, rgb, alpha: float = 1.0, fill: bool = True, lw: float = 2.0):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        ang = rot + i * math.pi / points
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    ctx.save()
    ctx.move_to(pts[0][0], pts[0][1])
    for px, py in pts[1:]:
        ctx.line_to(px, py)
    ctx.close_path()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    if fill:
        ctx.fill()
    else:
        ctx.set_line_width(lw)
        ctx.stroke()
    ctx.restore()


def draw_lightning(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float, rgb, seed: int = 0, segments: int = 12, jitter: float = 28.0, lw: float = 3.0, alpha: float = 1.0):
    dx, dy = x2 - x1, y2 - y1
    dist = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    pts = [(x1, y1)]
    for i in range(1, segments):
        t = i / segments
        h = math.sin(seed * 17.3 + i * 11.7) * math.cos(seed * 5.1 + i * 23.9)
        off = h * jitter * (1.0 - abs(t - 0.5) * 1.4)
        pts.append((x1 + dx * t + nx * off, y1 + dy * t + ny * off))
    pts.append((x2, y2))

    # Outer glow stroke
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for mult, a_mult in [(3.2, 0.25), (1.0, 1.0)]:
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha * a_mult))
        ctx.set_line_width(lw * mult)
        ctx.move_to(pts[0][0], pts[0][1])
        for px, py in pts[1:]:
            ctx.line_to(px, py)
        ctx.stroke()
    # White core
    ctx.set_source_rgba(1, 1, 1, clamp(alpha * 0.85))
    ctx.set_line_width(max(1.0, lw * 0.45))
    ctx.move_to(pts[0][0], pts[0][1])
    for px, py in pts[1:]:
        ctx.line_to(px, py)
    ctx.stroke()
    ctx.restore()


def draw_gear(ctx: cairo.Context, cx: float, cy: float, r: float, teeth: int, rot: float, rgb, alpha: float = 0.8, lw: float = 2.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    ctx.set_line_width(lw)
    r_in = r * 0.84
    r_out = r * 1.02
    step = math.tau / teeth
    for i in range(teeth):
        a0 = i * step
        a1 = a0 + step * 0.25
        a2 = a0 + step * 0.5
        a3 = a0 + step * 0.75
        if i == 0:
            ctx.move_to(r_in * math.cos(a0), r_in * math.sin(a0))
        else:
            ctx.line_to(r_in * math.cos(a0), r_in * math.sin(a0))
        ctx.line_to(r_out * math.cos(a1), r_out * math.sin(a1))
        ctx.line_to(r_out * math.cos(a2), r_out * math.sin(a2))
        ctx.line_to(r_in * math.cos(a3), r_in * math.sin(a3))
    ctx.close_path()
    ctx.stroke()
    ctx.arc(0, 0, r * 0.52, 0, math.tau)
    ctx.stroke()
    for i in range(6):
        ang = i * math.tau / 6
        ctx.move_to(r * 0.2 * math.cos(ang), r * 0.2 * math.sin(ang))
        ctx.line_to(r * 0.52 * math.cos(ang), r * 0.52 * math.sin(ang))
    ctx.stroke()
    ctx.restore()


def draw_chain(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float, rgb, alpha: float = 0.9, links: int = 12, lw: float = 3.0, progress: float = 1.0):
    if progress <= 0.01:
        return
    ex = lerp(x1, x2, clamp(progress))
    ey = lerp(y1, y2, clamp(progress))
    ang = math.atan2(ey - y1, ex - x1)
    dist = math.hypot(ex - x1, ey - y1)
    if dist < 4:
        return
    n = max(2, int(links * clamp(progress)))
    step = dist / n
    ctx.save()
    ctx.translate(x1, y1)
    ctx.rotate(ang)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    ctx.set_line_width(lw)
    for i in range(n):
        lx = (i + 0.5) * step
        rx = step * 0.58
        ry = 6.5 if i % 2 == 0 else 3.2
        ctx.save()
        ctx.translate(lx, 0)
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1.0, 0, math.tau)
        ctx.restore()
        ctx.stroke()
    ctx.restore()


def draw_human_figure(ctx: cairo.Context, cx: float, cy: float, scale: float, rgb, alpha: float = 0.9, wireframe: bool = False, lying: float = 0.0, glow: float = 0.5, lw: float = 2.5):
    """Draw stylized geometric human silhouette / wireframe. lying=0 upright, lying=1 collapsed."""
    ctx.save()
    ctx.translate(cx, cy)
    if lying > 0.01:
        ctx.rotate(lying * (math.pi / 2.0 - 0.12))
    ctx.scale(scale, scale)

    if glow > 0.01:
        draw_glow_circle(ctx, 0, -20, 130, rgb, alpha * glow * 0.45)

    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    # Head
    ctx.arc(0, -108, 22, 0, math.tau)
    ctx.stroke()
    # Neck + Spine
    ctx.move_to(0, -86); ctx.line_to(0, 18); ctx.stroke()
    # Torso diamond/trapezoid
    torso = [(-38, -72), (38, -72), (24, 18), (-24, 18)]
    ctx.move_to(*torso[0])
    for p in torso[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.stroke()
    # Arms
    ctx.move_to(-38, -72); ctx.line_to(-66, -16); ctx.line_to(-56, 36); ctx.stroke()
    ctx.move_to(38, -72); ctx.line_to(66, -16); ctx.line_to(56, 36); ctx.stroke()
    # Legs
    ctx.move_to(-18, 18); ctx.line_to(-26, 86); ctx.line_to(-30, 145); ctx.stroke()
    ctx.move_to(18, 18); ctx.line_to(26, 86); ctx.line_to(30, 145); ctx.stroke()

    if wireframe:
        ctx.set_line_width(lw * 0.55)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha * 0.6))
        for yy in [-50, -28, -6]:
            ctx.move_to(-30, yy); ctx.line_to(30, yy); ctx.stroke()
        ctx.move_to(-38, -72); ctx.line_to(24, 18); ctx.stroke()
        ctx.move_to(38, -72); ctx.line_to(-24, 18); ctx.stroke()

    # Chest spark
    draw_glow_circle(ctx, 0, -45, 22, (1.0, 0.95, 0.65), alpha * 0.9)
    ctx.restore()


def draw_lion_serpent(ctx: cairo.Context, cx: float, cy: float, scale: float, t: float, impact: float, rgb, progress: float = 1.0, alpha: float = 1.0):
    """Abstract geometric Lion-headed Serpent totem (Yaldabaoth)."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(scale, scale)

    # Winding serpent body (sine wave)
    body_pts = []
    for i in range(42):
        u = i / 41.0
        sy = -35 + u * 210
        sx = math.sin(u * 9.5 - t * 4.2) * (42 + u * 55)
        body_pts.append((sx, sy))
    draw_stroke_polyline(ctx, body_pts, progress, rgb, alpha * 0.9, lw=8.0)
    draw_stroke_polyline(ctx, body_pts, progress, (1.0, 0.6, 0.3), alpha * 0.5, lw=2.5)

    # Geometric Lion Mane (spiky radial rays)
    if progress > 0.2:
        mp = clamp((progress - 0.2) / 0.8)
        draw_star(ctx, 0, -72, 95 + impact * 12, 58, 12, t * 0.4, rgb, alpha * 0.7 * mp, fill=False, lw=3.0)
        # Angular Lion Face
        face = [(-48, -98), (0, -124), (48, -98), (38, -42), (0, -24 + impact * 10), (-38, -42)]
        draw_stroke_polyline(ctx, face, mp, rgb, alpha, lw=4.0, closed=True)
        # Burning crimson eyes
        for ex in (-20, 20):
            draw_glow_circle(ctx, ex, -82, 16 + impact * 6, (1.0, 0.15, 0.15), alpha * mp)
            ctx.set_source_rgba(1.0, 0.9, 0.7, alpha * mp)
            ctx.move_to(ex - 9, -82); ctx.line_to(ex + 9, -82); ctx.set_line_width(3.0); ctx.stroke()
    ctx.restore()


def draw_fractal_tree(ctx: cairo.Context, x: float, y: float, length: float, angle: float, depth: int, max_depth: int, progress: float, rgb, t: float, impact: float):
    if depth <= 0 or progress <= 0.01:
        return
    level_idx = max_depth - depth
    lvl_start = level_idx / max_depth * 0.75
    lvl_prog = clamp((progress - lvl_start) / (1.0 / max_depth * 1.4))
    if lvl_prog <= 0.01:
        return
    sway = math.sin(t * 2.0 + depth * 0.9) * 0.04
    ang = angle + sway
    ex = x + length * lvl_prog * math.cos(ang)
    ey = y + length * lvl_prog * math.sin(ang)

    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(0.45 + 0.55 * (depth / max_depth)))
    ctx.set_line_width(max(1.2, depth * 1.3))
    ctx.move_to(x, y)
    ctx.line_to(ex, ey)
    ctx.stroke()

    if lvl_prog >= 0.85 and depth > 1:
        if impact > 0.25 and depth <= 3:
            draw_glow_circle(ctx, ex, ey, 6 + impact * 8, (0.98, 0.92, 0.55), 0.75)
        draw_fractal_tree(ctx, ex, ey, length * 0.72, ang - 0.42, depth - 1, max_depth, progress, rgb, t, impact)
        draw_fractal_tree(ctx, ex, ey, length * 0.72, ang + 0.42, depth - 1, max_depth, progress, rgb, t, impact)


def draw_ambient_stars(ctx: cairo.Context, t: float, accent_rgb, count: int = 42):
    for i in range(count):
        sx = ((i * 197.3 + t * (6 + (i % 5) * 3)) % (W + 40)) - 20
        sy = ((i * 313.7 + math.sin(t * 0.6 + i) * 14) % (H + 40)) - 20
        tw = 0.2 + 0.45 * (0.5 + 0.5 * math.sin(t * 2.5 + i * 1.7))
        r = 1.0 + (i % 3) * 0.8
        ctx.set_source_rgba(
            lerp(0.85, accent_rgb[0], 0.4),
            lerp(0.90, accent_rgb[1], 0.4),
            lerp(1.00, accent_rgb[2], 0.4),
            tw * 0.55,
        )
        ctx.arc(sx, sy, r, 0, math.tau)
        ctx.fill()


# ==========================================
# Camera Choreography Engine
# ==========================================

def apply_camera(ctx: cairo.Context, camera_desc: str, progress: float, t_sec: float, impact: float, beat_idx: int):
    """Parse Chinese 【镜头】 directive and apply smooth + beat-driven 2D camera matrix."""
    zoom = 1.0
    tx, ty = 0.0, 0.0
    rot = 0.0

    # Zoom behaviors
    if "1.0 → 1.35" in camera_desc or "极远缓慢推进" in camera_desc:
        zoom = lerp(1.0, 1.35, ease_in_out(progress))
    elif "Crash Zoom-Out" in camera_desc or "瞬间急拉" in camera_desc:
        zoom = lerp(1.55, 1.0, ease_out_cubic(clamp(progress * 2.2)))
    elif "急推" in camera_desc or "猛推" in camera_desc or "贴脸" in camera_desc or "极速向中心压缩" in camera_desc or "逼近" in camera_desc:
        zoom = lerp(0.95, 1.28, ease_out_cubic(progress)) + impact * 0.04
    elif "推进" in camera_desc:
        zoom = lerp(1.0, 1.16, progress)
    elif "拉远" in camera_desc or "后拉" in camera_desc or "后推" in camera_desc:
        zoom = lerp(1.22, 0.96, ease_out_cubic(progress))

    # Pan / travel behaviors
    if "向下平移" in camera_desc or "下坠" in camera_desc or "下移" in camera_desc or "沉降" in camera_desc:
        ty = lerp(-24, 24, progress)
    elif "拉升" in camera_desc or "上升" in camera_desc or "飙升" in camera_desc or "冲顶" in camera_desc:
        ty = lerp(26, -26, progress)
    elif "横移" in camera_desc:
        tx = lerp(-35, 35, progress)

    # Rotation
    if "顺时针" in camera_desc or "旋转" in camera_desc:
        rot = lerp(-0.08, 0.08, progress)
    elif "微倾" in camera_desc:
        rot = -0.04 * math.sin(progress * math.pi)

    # Shake / handheld wobble
    if "震" in camera_desc or "Shake" in camera_desc or "抖动" in camera_desc:
        amp = 14.0 if ("剧烈" in camera_desc or "强烈" in camera_desc) else 7.0
        sh = amp * impact
        tx += math.sin(t_sec * 65.0) * sh
        ty += math.cos(t_sec * 73.0) * sh
        rot += math.sin(t_sec * 52.0) * 0.012 * impact
    elif "手摇" in camera_desc or "晃动" in camera_desc:
        tx += math.sin(t_sec * 3.1) * 9.0 + math.cos(t_sec * 6.7) * 4.0
        ty += math.cos(t_sec * 2.7) * 7.0

    # Freeze frame override (Scene 33 / 44)
    if "静止急停" in camera_desc or "冷峻定格" in camera_desc:
        zoom, tx, ty, rot = 1.0, 0.0, 0.0, 0.0

    ctx.translate(CX + tx, CY + ty)
    if abs(rot) > 1e-4:
        ctx.rotate(rot)
    if abs(zoom - 1.0) > 1e-4:
        ctx.scale(zoom, zoom)
    ctx.translate(-CX, -CY)


# ==========================================
# Transition Engine (Entry / Exit Overlays)
# ==========================================

def apply_transition_overlay(ctx: cairo.Context, trans_desc: str, local_frame: int, dur_frames: int, accent_rgb, fps: int = 24):
    """Render scene entry/exit transition overlay based on 【转场】 directive."""
    in_dur = max(6, int(fps * 0.55))
    t_in = clamp(local_frame / in_dur)
    inv_in = 1.0 - t_in

    if local_frame < in_dur:
        if "闪白" in trans_desc or "核爆级金白闪光" in trans_desc or "圣光全屏冲刷" in trans_desc:
            c = (1.0, 0.96, 0.80) if "金" in trans_desc else (1.0, 1.0, 1.0)
            ctx.set_source_rgba(c[0], c[1], c[2], inv_in ** 1.6 * 0.92)
            ctx.rectangle(0, 0, W, H); ctx.fill()
        elif "闪红" in trans_desc or "红白暴闪" in trans_desc or "频闪" in trans_desc or "红灯" in trans_desc:
            flash = 0.75 * inv_in if (local_frame % 3 != 0) else 0.15
            ctx.set_source_rgba(1.0, 0.1, 0.18, flash)
            ctx.rectangle(0, 0, W, H); ctx.fill()
        elif "水平光束" in trans_desc:
            bx = lerp(-120, W + 120, ease_out_cubic(t_in))
            pat = cairo.LinearGradient(bx - 160, 0, bx + 160, 0)
            pat.add_color_stop_rgba(0, accent_rgb[0], accent_rgb[1], accent_rgb[2], 0)
            pat.add_color_stop_rgba(0.5, 1, 1, 1, 0.85 * inv_in)
            pat.add_color_stop_rgba(1, accent_rgb[0], accent_rgb[1], accent_rgb[2], 0)
            ctx.set_source(pat)
            ctx.rectangle(0, 0, W, H); ctx.fill()
        elif "闪电" in trans_desc or "雷霆" in trans_desc or "电流" in trans_desc:
            draw_lightning(ctx, CX, 0, CX, H, (0.85, 0.96, 1.0), seed=local_frame, segments=14, jitter=45, lw=6.0 * inv_in, alpha=inv_in)
        elif "故障" in trans_desc or "Glitch" in trans_desc or "撕裂" in trans_desc:
            for k in range(8):
                gy = ((k * 97 + local_frame * 53) % H)
                gh = 8 + (k % 4) * 10
                ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.45 * inv_in)
                ctx.rectangle(0, gy, W, gh); ctx.fill()
        elif "纯黑渐亮" in trans_desc or "溶解" in trans_desc or "淡入" in trans_desc or "收束" in trans_desc:
            ctx.set_source_rgba(0.02, 0.03, 0.05, inv_in * 0.95)
            ctx.rectangle(0, 0, W, H); ctx.fill()
        elif "圆形光圈" in trans_desc:
            r = lerp(40, W * 0.85, ease_out_cubic(t_in))
            ctx.save()
            ctx.rectangle(0, 0, W, H)
            ctx.arc(CX, CY, r, 0, math.tau)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            ctx.set_source_rgba(0.02, 0.03, 0.06, 0.85 * inv_in)
            ctx.fill()
            ctx.restore()
        elif "黑幕" in trans_desc or "上下分屏" in trans_desc:
            h_bar = H * 0.45 * inv_in
            ctx.set_source_rgba(0.02, 0.03, 0.06, 0.92)
            ctx.rectangle(0, 0, W, h_bar); ctx.fill()
            ctx.rectangle(0, H - h_bar, W, h_bar); ctx.fill()
        elif "冲击波" in trans_desc or "爆裂" in trans_desc or "波纹" in trans_desc:
            r = lerp(20, W * 0.72, ease_out_cubic(t_in))
            draw_ring(ctx, CX, CY, r, accent_rgb, inv_in * 0.9, lw=12.0 * inv_in + 1.5)
        elif "左侧" in trans_desc or "右侧" in trans_desc:
            w_bar = W * inv_in
            x0 = 0 if "左侧" in trans_desc else (W - w_bar)
            ctx.set_source_rgba(0.035, 0.05, 0.086, 0.85 * inv_in)
            ctx.rectangle(x0, 0, w_bar, H); ctx.fill()
        else:
            # Subtle clean flash/fade
            ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], inv_in * 0.28)
            ctx.rectangle(0, 0, W, H); ctx.fill()

    # Smooth fade-out at end of final scene
    if "平滑淡出" in trans_desc:
        out_dur = max(24, int(dur_frames * 0.33))
        rem = dur_frames - local_frame
        if rem < out_dur:
            a = 1.0 - clamp(rem / out_dur)
            ctx.set_source_rgba(0.01, 0.015, 0.03, ease_in_cubic(a))
            ctx.rectangle(0, 0, W, H); ctx.fill()
