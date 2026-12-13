#!/usr/bin/env python3
"""
Custom PyCairo Vector Toolkit for Zoroastrianism Part 2: Historical Empires & Migrations.
Reusable historical architectural, nautical, calligraphic, and symbolic primitives.
"""
import math
import cairo
from mg_toolkit import (
    W, H, CX, CY, clamp, lerp, draw_text_centered,
    FONT_SERIF_BOLD, FONT_SANS_BOLD, FONT_SANS_REG,
)
from zoro_toolkit import draw_sacred_fire_altar, draw_faravahar

GOLD = (0.96, 0.72, 0.22)
AMBER = (0.98, 0.62, 0.14)
CRIMSON = (0.90, 0.26, 0.24)
AZURE = (0.28, 0.72, 0.96)
EMERALD = (0.16, 0.76, 0.56)
IVORY = (0.96, 0.95, 0.90)
SLATE = (0.62, 0.70, 0.80)


def ease_out(u: float) -> float:
    u = clamp(u)
    return 1.0 - (1.0 - u) ** 3


def draw_persepolis_column(ctx: cairo.Context, x: float, base_y: float, height: float, p: float, rgb=GOLD, alpha=1.0):
    """Fluted Achaemenid stone column with double-bull capital."""
    u = ease_out(p)
    if u <= 0.01:
        return
    h = height * u
    top_y = base_y - h
    w = height * 0.105
    ctx.save()
    # Base plinth
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.85 * alpha)
    ctx.set_line_width(2.0)
    ctx.rectangle(x - w * 1.15, base_y - 12, w * 2.3, 12)
    ctx.stroke()
    # Fluted shaft
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.16 * alpha)
    ctx.rectangle(x - w * 0.65, top_y + 22, w * 1.3, max(0, h - 34))
    ctx.fill()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.82 * alpha)
    ctx.rectangle(x - w * 0.65, top_y + 22, w * 1.3, max(0, h - 34))
    ctx.stroke()
    for k in (-0.35, 0.0, 0.35):
        ctx.set_line_width(1.0)
        ctx.move_to(x + w * k, top_y + 24)
        ctx.line_to(x + w * k, base_y - 14)
        ctx.stroke()
    # Double-bull capital silhouette
    if u > 0.65:
        cu = clamp((u - 0.65) / 0.35)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.92 * alpha * cu)
        ctx.set_line_width(2.2)
        ctx.rectangle(x - w * 1.2, top_y + 12, w * 2.4, 10)
        ctx.stroke()
        for sgn in (-1, 1):
            ctx.move_to(x, top_y + 12)
            ctx.curve_to(x + sgn * w * 0.8, top_y - 6, x + sgn * w * 1.5, top_y - 2, x + sgn * w * 1.45, top_y + 12)
            ctx.stroke()
    ctx.restore()


def draw_taq_kasra_arch(ctx: cairo.Context, cx: float, base_y: float, scale: float, p: float, t: float, imp: float, rgb=GOLD, alpha=1.0):
    """Iconic Sassanian parabolic vault of Taq Kasra at Ctesiphon."""
    u = ease_out(p)
    if u <= 0.01:
        return
    ctx.save()
    ctx.translate(cx, base_y)
    ctx.scale(scale, scale)
    # Warm inner glow
    pat = cairo.RadialGradient(0, -90, 10, 0, -90, 140)
    pat.add_color_stop_rgba(0, rgb[0], rgb[1], rgb[2], 0.30 * u * alpha + imp * 0.08)
    pat.add_color_stop_rgba(1, rgb[0], rgb[1], rgb[2], 0.0)
    ctx.set_source(pat)
    ctx.arc(0, -90, 140, 0, math.tau)
    ctx.fill()

    # Side palace facades with blind arcades
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.85 * alpha * u)
    ctx.set_line_width(2.2)
    for sgn in (-1, 1):
        fw = 135 * u
        ctx.rectangle(sgn * 76 if sgn > 0 else -76 - fw, -165, fw, 165)
        ctx.stroke()
        # Blind niche rows
        for row_y in (-145, -100, -55):
            for col in range(3):
                nx = sgn * (96 + col * 38)
                if abs(nx) - 76 < fw - 12:
                    ctx.set_line_width(1.3)
                    ctx.arc(nx, row_y, 10, math.pi, 0)
                    ctx.line_to(nx + 10, row_y + 24)
                    ctx.line_to(nx - 10, row_y + 24)
                    ctx.close_path()
                    ctx.stroke()

    # Central parabolic arch
    ctx.set_line_width(3.4)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.96 * alpha)
    pts = []
    steps = max(4, int(36 * u))
    for i in range(steps + 1):
        s = -1.0 + 2.0 * (i / 36.0)
        px = s * 76.0
        py = -190.0 * (1.0 - s * s)
        pts.append((px, py))
    ctx.move_to(pts[0][0], pts[0][1])
    for px, py in pts[1:]:
        ctx.line_to(px, py)
    ctx.stroke()
    # Inner arch rib
    ctx.set_line_width(1.6)
    ctx.set_source_rgba(1.0, 0.92, 0.72, 0.65 * alpha * u)
    ctx.move_to(pts[0][0] * 0.84, pts[0][1] * 0.88)
    for px, py in pts[1:]:
        ctx.line_to(px * 0.84, py * 0.88)
    ctx.stroke()
    ctx.restore()


def draw_crown(ctx: cairo.Context, cx: float, cy: float, scale: float, p: float, rgb=GOLD, alpha=1.0, tilt=0.0):
    """Sassanian/Achaemenid crenellated winged royal crown."""
    u = ease_out(p)
    if u <= 0.01:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(tilt)
    ctx.scale(scale * u, scale * u)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.22 * alpha)
    ctx.move_to(-55, 22)
    ctx.line_to(-65, -24)
    ctx.line_to(-32, -8)
    ctx.line_to(0, -36)
    ctx.line_to(32, -8)
    ctx.line_to(65, -24)
    ctx.line_to(55, 22)
    ctx.close_path()
    ctx.fill_preserve()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.95 * alpha)
    ctx.set_line_width(2.6)
    ctx.stroke()
    # Royal korymbos orb on top
    ctx.arc(0, -52, 13, 0, math.tau)
    ctx.stroke()
    ctx.restore()


def draw_sailing_dhow(ctx: cairo.Context, cx: float, cy: float, scale: float, p: float, t: float, rgb=GOLD, alpha=1.0):
    """Ancient Persian/Arabian Sea lateen-sail wooden dhow carrying a sacred fire lantern."""
    u = ease_out(p)
    if u <= 0.01:
        return
    bob = math.sin(t * 2.2) * 5.0
    rock = math.sin(t * 1.7) * 0.045
    ctx.save()
    ctx.translate(cx, cy + bob)
    ctx.rotate(rock)
    ctx.scale(scale * u, scale * u)
    # Hull
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.25 * alpha)
    ctx.move_to(-85, 0)
    ctx.curve_to(-65, 36, 55, 38, 92, -6)
    ctx.line_to(70, 6)
    ctx.line_to(-68, 6)
    ctx.close_path()
    ctx.fill_preserve()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.94 * alpha)
    ctx.set_line_width(2.6)
    ctx.stroke()
    # Mast & lateen triangular sail
    ctx.set_line_width(2.4)
    ctx.move_to(-6, 4)
    ctx.line_to(-6, -112)
    ctx.stroke()
    ctx.set_source_rgba(1.0, 0.96, 0.85, 0.22 * alpha)
    ctx.move_to(-4, -104)
    ctx.curve_to(48, -68, 62, -30, 56, -8)
    ctx.curve_to(22, -16, -2, -20, -4, -104)
    ctx.close_path()
    ctx.fill_preserve()
    ctx.set_source_rgba(1.0, 0.94, 0.78, 0.90 * alpha)
    ctx.set_line_width(2.0)
    ctx.stroke()
    # Sacred fire lantern glow on deck
    pat = cairo.RadialGradient(18, -6, 2, 18, -6, 26)
    pat.add_color_stop_rgba(0, 1.0, 0.92, 0.55, 0.95 * alpha)
    pat.add_color_stop_rgba(1, 0.96, 0.55, 0.12, 0.0)
    ctx.set_source(pat)
    ctx.arc(18, -6, 26, 0, math.tau)
    ctx.fill()
    ctx.restore()


def draw_milk_bowl(ctx: cairo.Context, cx: float, cy: float, scale: float, p: float, t: float, sugar_p: float = 0.0):
    """Iconic Parsi 'Full Bowl of Milk & Spoonful of Sugar' motif."""
    u = ease_out(p)
    if u <= 0.01:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(scale * u, scale * u)
    # Ornate brass bowl body
    ctx.set_source_rgba(0.86, 0.64, 0.24, 0.25)
    ctx.move_to(-120, -10)
    ctx.curve_to(-115, 76, -58, 94, 0, 94)
    ctx.curve_to(58, 94, 115, 76, 120, -10)
    ctx.close_path()
    ctx.fill_preserve()
    ctx.set_source_rgba(0.96, 0.78, 0.36, 0.95)
    ctx.set_line_width(3.0)
    ctx.stroke()
    # Foot ring
    ctx.rectangle(-46, 94, 92, 12)
    ctx.stroke()

    # Full-to-the-brim milk ellipse (turns warm golden-ivory as sugar dissolves)
    su = ease_out(sugar_p)
    mr = lerp(0.96, 1.00, su)
    mg = lerp(0.97, 0.92, su)
    mb = lerp(0.99, 0.68, su)
    ctx.save()
    ctx.translate(0, -10)
    ctx.scale(1.0, 0.26)
    ctx.set_source_rgba(mr, mg, mb, 0.92)
    ctx.arc(0, 0, 118, 0, math.tau)
    ctx.fill()
    ctx.set_source_rgba(0.98, 0.84, 0.42, 0.95)
    ctx.set_line_width(4.0)
    ctx.arc(0, 0, 118, 0, math.tau)
    ctx.stroke()
    # Golden dissolving ripples
    if su > 0.02:
        for k in range(3):
            rp = (su * 1.4 - k * 0.28 + t * 0.18) % 1.0
            ctx.set_source_rgba(0.98, 0.80, 0.28, (1.0 - rp) * 0.85 * su)
            ctx.set_line_width(3.0)
            ctx.arc(0, 0, 15 + rp * 96, 0, math.tau)
            ctx.stroke()
    ctx.restore()

    # Falling golden sugar crystals when sugar_p in (0, 1)
    if 0.02 < sugar_p < 0.95:
        for i in range(18):
            fall = (sugar_p * 1.8 + i * 0.09) % 1.0
            sx = math.sin(i * 2.7) * 26.0
            sy = lerp(-128, -14, fall)
            ctx.set_source_rgba(1.0, 0.96, 0.72, math.sin(fall * math.pi) * 0.95)
            ctx.arc(sx, sy, 2.5 + (i % 2), 0, math.tau)
            ctx.fill()
    ctx.restore()


def draw_waves(ctx: cairo.Context, y0: float, amp: float, t: float, rgb=AZURE, alpha=0.55, count=3):
    ctx.save()
    for k in range(count):
        yy = y0 + k * 24
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha * (1.0 - k * 0.22))
        ctx.set_line_width(2.0)
        ctx.move_to(0, yy)
        for x in range(0, W + 24, 24):
            wy = yy + math.sin(x * 0.014 + t * (1.6 + k * 0.4) + k * 1.4) * amp
            ctx.line_to(x, wy)
        ctx.stroke()
    ctx.restore()


def draw_scroll(ctx: cairo.Context, cx: float, cy: float, w: float, h: float, p: float, rgb=GOLD, lines=6):
    """Unfurling ancient Persian or Tang imperial scroll."""
    u = ease_out(p)
    if u <= 0.01:
        return
    cw = w * u
    ctx.save()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.14)
    ctx.rectangle(cx - cw / 2, cy - h / 2, cw, h)
    ctx.fill_preserve()
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.90)
    ctx.set_line_width(2.2)
    ctx.stroke()
    # Roll rods
    for sgn in (-1, 1):
        rx = cx + sgn * (cw / 2)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.95)
        ctx.rectangle(rx - 7, cy - h / 2 - 12, 14, h + 24)
        ctx.fill()
    # Decorative text lines
    if u > 0.35:
        lu = clamp((u - 0.35) / 0.65)
        for i in range(lines):
            ly = cy - h * 0.34 + i * (h * 0.68 / max(1, lines - 1))
            lw = cw * (0.72 if i % 2 == 0 else 0.56) * lu
            ctx.set_source_rgba(1.0, 0.93, 0.72, 0.55)
            ctx.set_line_width(2.0)
            ctx.move_to(cx - lw / 2, ly)
            ctx.line_to(cx + lw / 2, ly)
            ctx.stroke()
    ctx.restore()
