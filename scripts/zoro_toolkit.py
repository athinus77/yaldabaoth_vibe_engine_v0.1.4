#!/usr/bin/env python3
"""
Bespoke Zoroastrianism Sacred Vector Primitives for Vibe Beat Sync Engine.
All primitives support smooth progressive construction `progress` in [0..1],
serene continuous time `t`, soft beat pulse `imp`, and safe scale clamping.
"""
import math
import cairo
from mg_toolkit import (
    W, H, CX, CY, clamp, lerp, ease_out_cubic,
    draw_glow_circle, draw_ring, draw_stroke_polyline,
    polygon_points, draw_star, draw_human_figure, draw_text_centered,
    FONT_SANS_BOLD, FONT_SANS_REG, FONT_SERIF_BOLD,
)

GOLD = (0.98, 0.80, 0.24)
AMBER = (0.96, 0.56, 0.14)
CRIMSON = (0.92, 0.24, 0.22)
CYAN = (0.22, 0.76, 0.98)
EMERALD = (0.12, 0.82, 0.56)
IVORY = (1.0, 0.97, 0.88)


def draw_sacred_fire_altar(ctx: cairo.Context, cx: float, cy: float, scale: float, t: float, imp: float, rgb=GOLD, progress: float = 1.0, alpha: float = 1.0):
    """Ornate bronze Atash Behram chalice with layered undulating eternal flame & embers."""
    if progress <= 0.005 or alpha <= 0.005:
        return
    sc = max(0.05, float(scale))
    p = clamp(progress)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)

    # 1. Bronze chalice silhouette (progressive draw 0..0.45)
    p_altar = clamp(p / 0.45)
    bowl = [
        (-64, 10), (-78, -14), (78, -14), (64, 10),
        (36, 32), (24, 72), (56, 106), (68, 122),
        (-68, 122), (-56, 106), (-24, 72), (-36, 32),
    ]
    draw_stroke_polyline(ctx, bowl, p_altar, (0.85, 0.62, 0.28), 0.92 * alpha, lw=3.0, closed=True)
    if p_altar > 0.5:
        a_in = clamp((p_altar - 0.5) * 2.0) * alpha
        ctx.set_source_rgba(0.85, 0.62, 0.28, 0.16 * a_in)
        ctx.move_to(bowl[0][0], bowl[0][1])
        for bx, by in bowl[1:]:
            ctx.line_to(bx, by)
        ctx.close_path()
        ctx.fill()
        # Horizontal chalice decorative bands
        ctx.set_source_rgba(0.98, 0.82, 0.36, 0.65 * a_in)
        ctx.set_line_width(1.8)
        ctx.move_to(-52, 8); ctx.line_to(52, 8); ctx.stroke()
        ctx.move_to(-32, 68); ctx.line_to(32, 68); ctx.stroke()

    # 2. Layered sacred flame (0.25..1.0)
    if p > 0.22:
        pf = clamp((p - 0.22) / 0.78)
        sway = math.sin(t * 2.6) * 10.0
        sway2 = math.cos(t * 3.4) * 7.0
        fh = (128.0 + imp * 18.0) * pf
        draw_glow_circle(ctx, sway * 0.3, -24 - fh * 0.38, (96.0 + imp * 22.0) * pf, AMBER, 0.48 * alpha * pf)
        # Outer crimson-amber flame contour
        outer_f = [
            (-42 * pf, -14),
            (-52 * pf, -14 - fh * 0.38),
            (-18 * pf + sway * 0.6, -14 - fh * 0.75),
            (sway, -14 - fh),
            (22 * pf + sway * 0.6, -14 - fh * 0.72),
            (52 * pf, -14 - fh * 0.36),
            (42 * pf, -14),
        ]
        draw_stroke_polyline(ctx, outer_f, pf, rgb, 0.95 * alpha, lw=3.2, closed=True)
        # Inner bright gold flame
        inner_f = [
            (-22 * pf, -14),
            (-28 * pf, -14 - fh * 0.35),
            (sway2 * 0.8, -14 - fh * 0.72),
            (28 * pf, -14 - fh * 0.35),
            (22 * pf, -14),
        ]
        draw_stroke_polyline(ctx, inner_f, pf, IVORY, 0.92 * alpha, lw=2.2, closed=True)
        draw_glow_circle(ctx, sway2 * 0.4, -14 - fh * 0.35, 34 * pf + imp * 10, IVORY, 0.68 * alpha * pf)

        # Gentle rising embers
        for i in range(8):
            u = (t * 0.55 + i * 0.125) % 1.0
            ex = math.sin(u * 5.0 + i * 1.9) * (36.0 + u * 26.0)
            ey = lerp(-24.0, -185.0, u)
            draw_glow_circle(ctx, ex, ey, (4.5 + (i % 2) * 2.0) * pf, GOLD, math.sin(u * math.pi) * 0.85 * alpha * pf)

    ctx.restore()


def draw_faravahar(ctx: cairo.Context, cx: float, cy: float, scale: float, t: float, imp: float, rgb=GOLD, progress: float = 1.0, alpha: float = 1.0, highlight_part: str = ""):
    """Iconic geometric Faravahar winged solar symbol with optional part highlighting."""
    if progress <= 0.005 or alpha <= 0.005:
        return
    sc = max(0.05, float(scale))
    p = clamp(progress)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)

    def part_col(name: str, base_col=rgb):
        if not highlight_part:
            return base_col, 0.92 * alpha
        if highlight_part == name:
            return IVORY, 1.0 * alpha
        return base_col, 0.32 * alpha

    # Soft radiant solar aura behind central eternity ring
    draw_glow_circle(ctx, 0, 0, (125 + imp * 16) * p, rgb, 0.28 * alpha * p)

    # 1. Central Eternity Ring (0.0..0.35)
    p_ring = clamp(p / 0.35)
    c_ring, a_ring = part_col("ring")
    draw_ring(ctx, 0, 0, 44.0 * p_ring + imp * 2.5, c_ring, a_ring, lw=4.2)
    draw_ring(ctx, 0, 0, 34.0 * p_ring, c_ring, a_ring * 0.65, lw=1.6, dash=[6, 5])

    # 2. Triple-tiered Wings (left & right, 0.18..0.75)
    if p > 0.18:
        pw = clamp((p - 0.18) / 0.57)
        c_w, a_w = part_col("wings")
        flutter = math.sin(t * 1.4) * 4.0
        for sign in (-1, 1):
            for tier, (y0, w_len, h_drop) in enumerate([(-22, 235, 18), (-2, 212, 18), (18, 182, 16)]):
                pts = [
                    (sign * 42, y0),
                    (sign * (42 + w_len * pw), y0 - 8 + flutter * (tier * 0.35 + 0.5)),
                    (sign * (42 + (w_len - 18) * pw), y0 + h_drop + flutter * (tier * 0.35 + 0.5)),
                    (sign * 40, y0 + h_drop),
                ]
                draw_stroke_polyline(ctx, pts, pw, c_w, a_w * (1.0 - tier * 0.12), lw=2.6, closed=True)
                # Feather ribs
                n_ribs = int(9 * pw)
                ctx.set_source_rgba(c_w[0], c_w[1], c_w[2], a_w * 0.45)
                ctx.set_line_width(1.2)
                for r_i in range(1, n_ribs):
                    rx = sign * (42 + r_i * (w_len / 10.0))
                    ctx.move_to(rx, y0 - 2); ctx.line_to(rx - sign * 5, y0 + h_drop - 2); ctx.stroke()

    # 3. Triple-tiered Tail Feathers (0.35..0.82)
    if p > 0.35:
        pt = clamp((p - 0.35) / 0.47)
        c_t, a_t = part_col("tail")
        for tier, (yt, w_top, w_bot, ht) in enumerate([(44, 34, 48, 22), (68, 48, 64, 22), (92, 64, 78, 22)]):
            pts = [(-w_top * pt, yt), (w_top * pt, yt), (w_bot * pt, yt + ht), (-w_bot * pt, yt + ht)]
            draw_stroke_polyline(ctx, pts, pt, c_t, a_t * (0.95 - tier * 0.14), lw=2.2, closed=True)

    # 4. Twin Streamers / Loops (0.45..0.90)
    if p > 0.45:
        ps = clamp((p - 0.45) / 0.45)
        c_s, a_s = part_col("streamers")
        sway = math.sin(t * 1.8) * 6.0
        for sign in (-1, 1):
            st_pts = [
                (sign * 34, 28),
                (sign * 78, 56 + sway * sign * 0.4),
                (sign * 116, 98 + sway * sign),
                (sign * 138, 86 + sway * sign),
            ]
            draw_stroke_polyline(ctx, st_pts, ps, c_s, a_s, lw=2.8)
            if ps > 0.8:
                draw_glow_circle(ctx, st_pts[-1][0], st_pts[-1][1], 8 + imp * 3, GOLD if sign > 0 else CRIMSON, 0.75 * alpha)

    # 5. Wise Elder Upper Figure + Upward Hand + Covenant Ring (0.50..1.0)
    if p > 0.50:
        pe = clamp((p - 0.50) / 0.50)
        c_e, a_e = part_col("elder")
        # Torso & crown
        torso = [(-18, -32), (-14, -84), (0, -96), (14, -84), (18, -32)]
        draw_stroke_polyline(ctx, torso, pe, c_e, a_e, lw=2.8, closed=True)
        # Head & Persian cylindrical crown
        draw_ring(ctx, 0, -104, 15 * pe, c_e, a_e, lw=2.6)
        crown = [(-13 * pe, -118), (-15 * pe, -138), (15 * pe, -138), (13 * pe, -118)]
        draw_stroke_polyline(ctx, crown, pe, c_e, a_e, lw=2.4, closed=True)
        # Right hand pointing upward/forward
        draw_stroke_polyline(ctx, [(16, -68), (54 * pe, -86), (66 * pe, -102)], pe, c_e, a_e, lw=2.8)
        # Left hand holding covenant ring
        draw_stroke_polyline(ctx, [(-16, -68), (-52 * pe, -62)], pe, c_e, a_e, lw=2.8)
        draw_ring(ctx, -64 * pe, -62, 12 * pe + imp * 2, IVORY if highlight_part == "elder" else c_e, a_e, lw=2.6)

    ctx.restore()


def draw_cosmic_clock_12000(ctx: cairo.Context, cx: float, cy: float, r: float, t: float, imp: float, progress: float = 1.0, active_q: int = -1):
    """4-quadrant 12,000-year Bundahishn cosmic dial."""
    p = clamp(progress)
    draw_ring(ctx, cx, cy, r * p + imp * 4, GOLD, 0.85 * p, lw=2.8)
    draw_ring(ctx, cx, cy, r * 0.68 * p, CYAN, 0.45 * p, lw=1.6, dash=[6, 6])
    quads = [
        ("第一纪 · 灵界创世", "1–3000 年", -math.pi * 0.75, (0.38, 0.65, 0.98)),
        ("第二纪 · 物质创世", "3001–6000 年", -math.pi * 0.25, EMERALD),
        ("第三纪 · 善恶混合", "6001–9000 年", math.pi * 0.25, CRIMSON),
        ("第四纪 · 救世分离", "9001–12000 年", math.pi * 0.75, GOLD),
    ]
    # Axis dividers
    for a in (0, math.pi / 2, math.pi, math.pi * 1.5):
        ctx.set_source_rgba(0.98, 0.82, 0.30, 0.45 * p); ctx.set_line_width(1.6)
        ctx.move_to(cx, cy); ctx.line_to(cx + math.cos(a) * r * p, cy + math.sin(a) * r * p); ctx.stroke()

    for idx, (lbl, yrs, ang, col) in enumerate(quads):
        qp = clamp((p - idx * 0.18) / 0.35)
        if qp <= 0.01:
            continue
        is_act = (active_q == idx or active_q < 0)
        qx = cx + math.cos(ang) * (r * 0.84)
        qy = cy + math.sin(ang) * (r * 0.84)
        draw_glow_circle(ctx, qx, qy, (28 if is_act else 16) * qp + imp * 5, col, (0.78 if is_act else 0.35) * qp)
        lx = cx + math.cos(ang) * (r + 86)
        ly = cy + math.sin(ang) * (r + 44)
        draw_text_centered(ctx, lbl, lx, ly - 10, 17, (int(col[0]*255), int(col[1]*255), int(col[2]*255), 255), FONT_SANS_BOLD, alpha=qp * (1.0 if is_act else 0.45))
        draw_text_centered(ctx, yrs, lx, ly + 12, 14, (203, 213, 225, 220), FONT_SANS_REG, alpha=qp * (0.9 if is_act else 0.35))

    # Slowly sweeping golden cosmic hand
    hand_ang = -math.pi + (active_q * math.pi / 2 + math.pi / 4 if active_q >= 0 else t * 0.35)
    ctx.set_source_rgba(1.0, 0.96, 0.82, 0.9 * p); ctx.set_line_width(2.6)
    ctx.move_to(cx, cy); ctx.line_to(cx + math.cos(hand_ang) * r * 0.62 * p, cy + math.sin(hand_ang) * r * 0.62 * p); ctx.stroke()
    draw_glow_circle(ctx, cx, cy, 14 * p + imp * 4, IVORY, 0.9 * p)


def draw_dakhma_tower(ctx: cairo.Context, cx: float, cy: float, scale: float, t: float, imp: float, progress: float = 1.0, top_view: bool = False):
    """Tower of Silence (Dakhma) — either hilltop silhouette or 3-ring top-down blueprint + circling birds."""
    sc = max(0.05, float(scale))
    p = clamp(progress)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)

    if top_view:
        # 3 concentric stone rings + central ossuary lime well
        for idx, (rr, col, lbl) in enumerate([(155, (0.85, 0.64, 0.32), "外环"), (110, (0.92, 0.74, 0.42), "中环"), (64, (0.98, 0.84, 0.52), "内环")]):
            rp = clamp((p - idx * 0.16) / 0.45)
            draw_ring(ctx, 0, 0, rr * rp, col, 0.88 * rp, lw=3.0 - idx * 0.4)
        # Radial stone dividers
        if p > 0.45:
            pr = clamp((p - 0.45) / 0.4)
            ctx.set_source_rgba(0.88, 0.72, 0.42, 0.32 * pr); ctx.set_line_width(1.2)
            for k in range(12):
                ang = k * (math.tau / 12.0)
                ctx.move_to(math.cos(ang) * 28, math.sin(ang) * 28)
                ctx.line_to(math.cos(ang) * 155 * pr, math.sin(ang) * 155 * pr)
                ctx.stroke()
        draw_glow_circle(ctx, 0, 0, 26 * p + imp * 6, (0.96, 0.90, 0.72), 0.72 * p)
        draw_ring(ctx, 0, 0, 26 * p, IVORY, 0.9 * p, lw=2.2)
        # 2 peaceful circling vulture silhouettes
        for b in range(2):
            ang = t * 0.55 + b * math.pi
            bx, by = math.cos(ang) * 125, math.sin(ang) * 125
            wing = [(bx - 16, by - 5), (bx, by + 4), (bx + 16, by - 5)]
            draw_stroke_polyline(ctx, wing, p, IVORY, 0.88, lw=2.4)
    else:
        # Desert hill silhouette + circular tower on peak
        hill = [(-310, 130), (-155, 25), (-72, -18), (72, -18), (155, 25), (310, 130)]
        draw_stroke_polyline(ctx, hill, clamp(p / 0.55), (0.76, 0.56, 0.34), 0.85, lw=2.6)
        tower = [(-68, -18), (-64, -74), (64, -74), (68, -18)]
        draw_stroke_polyline(ctx, tower, clamp((p - 0.25) / 0.55), GOLD, 0.95, lw=3.2, closed=True)
        draw_glow_circle(ctx, 0, -115, 78 * p + imp * 12, AMBER, 0.32 * p)
        for b in range(3):
            ang = t * 0.48 + b * 2.1
            bx, by = math.cos(ang) * (95 + b * 22), -118 + math.sin(ang) * 24
            draw_stroke_polyline(ctx, [(bx - 12, by - 4), (bx, by + 3), (bx + 12, by - 4)], p, IVORY, 0.82, lw=2.0)

    ctx.restore()


def draw_chinvat_bridge(ctx: cairo.Context, cx: float, cy: float, t: float, imp: float, progress: float = 1.0, mode: str = "neutral"):
    """Chinvat Bridge of Judgment: 'neutral', 'wide' (Garodman), or 'razor' (Abyss)."""
    p = clamp(progress)
    # Abyss mist below
    for k in range(5):
        mx = cx - 280 + k * 140 + math.sin(t + k) * 18
        draw_glow_circle(ctx, mx, cy + 120, 72, (0.28, 0.14, 0.36) if mode != "wide" else (0.14, 0.58, 0.46), 0.28 * p)

    if mode == "wide":
        # Wide luminous highway expanding toward House of Song
        left_e = [(cx - 320, cy + 95), (cx - 120, cy - 10), (cx - 58, cy - 105)]
        right_e = [(cx + 320, cy + 95), (cx + 120, cy - 10), (cx + 58, cy - 105)]
        draw_stroke_polyline(ctx, left_e, p, GOLD, 0.95, lw=3.6)
        draw_stroke_polyline(ctx, right_e, p, GOLD, 0.95, lw=3.6)
        draw_glow_circle(ctx, cx, cy - 110, 95 * p + imp * 18, (0.20, 0.90, 0.65), 0.62 * p)
        draw_star(ctx, cx, cy - 110, 46 * p + imp * 8, 18 * p, 8, t * 0.35, IVORY, 0.9 * p)
    elif mode == "razor":
        # Razor-sharp thin crimson-silver line over dark chasm
        blade = [(cx - 360, cy + 55), (cx, cy - 42), (cx + 360, cy + 55)]
        draw_stroke_polyline(ctx, blade, p, (0.94, 0.35, 0.35), 0.95, lw=1.8)
        draw_glow_circle(ctx, cx, cy - 42, 22 + imp * 8, CRIMSON, 0.72 * p)
    else:
        # Arched luminous bridge across chasm
        pts = [(cx - 340 + i * 20, cy + 68 - math.sin(i / 34.0 * math.pi) * 135) for i in range(35)]
        draw_stroke_polyline(ctx, pts, p, GOLD, 0.95, lw=3.4)
        pts_low = [(x, y + 16) for x, y in pts]
        draw_stroke_polyline(ctx, pts_low, p, AMBER, 0.55, lw=1.6)
        # Soul orb gliding across
        u = clamp((p - 0.25) / 0.75)
        sx = lerp(cx - 280, cx + 220, u)
        sy = cy + 68 - math.sin(u * math.pi) * 135 - 16
        draw_glow_circle(ctx, sx, sy, 22 + imp * 8, IVORY, 0.92 * p)


def draw_primordial_ox(ctx: cairo.Context, cx: float, cy: float, scale: float, t: float, imp: float, rgb=IVORY, progress: float = 1.0, alpha: float = 1.0):
    """Minimalist sacred geometric bull/ox silhouette (Gavaevodata)."""
    sc = max(0.05, float(scale))
    p = clamp(progress)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)
    draw_glow_circle(ctx, 0, -10, 88 * p + imp * 12, rgb, 0.26 * alpha * p)
    body = [(-78, 36), (-68, -28), (-22, -46), (44, -40), (76, -12), (68, 44), (44, 44), (36, 12), (-32, 12), (-46, 44)]
    draw_stroke_polyline(ctx, body, p, rgb, 0.92 * alpha, lw=3.0, closed=True)
    # Crescent lunar horns
    horns = [(52, -40), (74, -76), (92, -52), (76, -32)]
    draw_stroke_polyline(ctx, horns, clamp((p - 0.3) / 0.7), GOLD, 0.95 * alpha, lw=2.8)
    ctx.restore()
