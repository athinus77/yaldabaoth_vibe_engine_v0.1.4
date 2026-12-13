"""
Cross-era Soviet Operational Military Symbol Renderer (Ancient -> Modern) for PyCairo.
Isomorphic mirror of src/components/wargame/sovietSymbols.tsx.
"""
import math
import cairo

PAPER = (0.973, 0.957, 0.918)
INK = (0.118, 0.106, 0.094)


def _poly(ctx: cairo.Context, pts, fill_rgb=None, stroke_rgb=None, lw: float = 2.2):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    if fill_rgb is not None:
        ctx.set_source_rgb(*fill_rgb)
        if stroke_rgb is not None:
            ctx.fill_preserve()
        else:
            ctx.fill()
    if stroke_rgb is not None:
        ctx.set_source_rgb(*stroke_rgb)
        ctx.set_line_width(lw)
        ctx.stroke()


def _round_rect(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_soviet_symbol(ctx: cairo.Context, branch: str, rgb, heading_deg: float = 0.0):
    """Draw any of the 28 cross-era Soviet operational symbols centered at (0, 0)."""
    ctx.save()
    if heading_deg and branch in ("phalanx", "archer", "chariot", "cannon", "infantry", "armor", "artillery", "rocket_artillery", "missile", "drone"):
        ctx.rotate(math.radians(heading_deg))

    # --- 1. ANCIENT & CLASSICAL ---
    if branch == "phalanx":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-16, -5, 32, 11); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.stroke()
        for x in (-10, -3, 3, 10):
            ctx.move_to(x, -5); ctx.line_to(x, -16); ctx.set_line_width(2.0); ctx.stroke()
    elif branch == "archer":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4)
        ctx.move_to(-12, 10); ctx.curve_to(-4, -8, 4, -8, 12, 10); ctx.stroke()
        ctx.set_line_width(1.4); ctx.move_to(-12, 10); ctx.line_to(12, 10); ctx.stroke()
        ctx.set_line_width(2.0); ctx.move_to(0, 12); ctx.line_to(0, -14); ctx.stroke()
        _poly(ctx, [(0, -18), (4, -11), (-4, -11)], fill_rgb=rgb)
    elif branch == "chariot":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-10, -8, 20, 14); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        for wx in (-13, 13):
            ctx.arc(wx, 4, 5, 0, math.tau); ctx.stroke()
        ctx.move_to(0, -8); ctx.line_to(0, -17); ctx.stroke()
    elif branch == "cavalry":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-16, -10, 32, 20); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.stroke()
        ctx.move_to(-16, 10); ctx.line_to(16, -10); ctx.set_line_width(2.6); ctx.stroke()
    elif branch == "siege":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.6)
        ctx.move_to(-14, 11); ctx.line_to(14, 11); ctx.stroke()
        ctx.move_to(-6, 11); ctx.line_to(8, -12); ctx.stroke()
        ctx.move_to(6, 11); ctx.line_to(0, 0); ctx.stroke()
        ctx.arc(10, -14, 4, 0, math.tau); ctx.fill()
    elif branch == "galley":
        _poly(ctx, [(-17, 2), (13, 2), (19, -2), (13, -5), (-14, -5)], fill_rgb=PAPER, stroke_rgb=rgb, lw=2.2)
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.6)
        for x in (-8, -2, 4, 10):
            ctx.move_to(x, 2); ctx.line_to(x - 3, 10); ctx.stroke()
    elif branch == "camp":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-15, -11, 30, 22); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.set_dash([5, 2]); ctx.stroke(); ctx.set_dash([])
        _poly(ctx, [(-7, 6), (0, -7), (7, 6)], fill_rgb=rgb)

    # --- 2. GUNPOWDER & NAPOLEONIC ---
    elif branch == "musketeer":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-18, -7, 36, 14); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.stroke()
        ctx.set_line_width(1.8)
        ctx.move_to(-14, -5); ctx.line_to(14, 5); ctx.stroke()
        ctx.move_to(14, -5); ctx.line_to(-14, 5); ctx.stroke()
    elif branch == "cannon":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(4.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-10, 4); ctx.line_to(16, -6); ctx.stroke()
        ctx.set_source_rgb(*PAPER); ctx.arc(-4, 6, 7, 0, math.tau); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.arc(-4, 6, 2.2, 0, math.tau); ctx.fill()
    elif branch == "sail_ship":
        _poly(ctx, [(-15, 6), (15, 6), (11, 12), (-11, 12)], fill_rgb=rgb)
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.0); ctx.move_to(0, 6); ctx.line_to(0, -15); ctx.stroke()
        ctx.move_to(0, -13); ctx.curve_to(11, -8, 11, -2, 0, 2); ctx.close_path()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.8); ctx.stroke()
    elif branch == "fort":
        pts = [(0, -15), (5, -5), (15, -5), (7, 3), (11, 14), (0, 7), (-11, 14), (-7, 3), (-15, -5), (-5, -5)]
        _poly(ctx, pts, fill_rgb=PAPER, stroke_rgb=rgb, lw=2.2)

    # --- 3. INDUSTRIAL & WWII SOVIET STANDARD ---
    elif branch == "hq":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.6)
        ctx.move_to(-12, 14); ctx.line_to(-12, -18); ctx.stroke()
        _poly(ctx, [(-12, -18), (16, -18), (9, -10), (16, -2), (-12, -2)], fill_rgb=rgb, stroke_rgb=INK, lw=1.2)
        ctx.set_source_rgb(*rgb); ctx.arc(-12, 14, 3, 0, math.tau); ctx.fill()
    elif branch == "infantry":
        ctx.move_to(-16, 10); ctx.curve_to(-6, -14, 6, -14, 16, 10); ctx.close_path()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.stroke()
        ctx.set_line_width(1.8)
        ctx.move_to(-9, 6); ctx.line_to(9, -3); ctx.stroke()
        ctx.move_to(9, 6); ctx.line_to(-9, -3); ctx.stroke()
    elif branch == "armor":
        _round_rect(ctx, -18, -8, 36, 16, 8)
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.6); ctx.stroke()
        ctx.arc(0, 0, 5, 0, math.tau); ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(4, 0); ctx.line_to(22, 0); ctx.set_line_width(2.6); ctx.stroke()
    elif branch == "artillery":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.8)
        ctx.arc(0, 8, 14, math.pi, 0); ctx.stroke()
        ctx.arc(0, 6, 4, 0, math.tau); ctx.fill()
        ctx.set_line_width(2.2); ctx.move_to(0, 2); ctx.line_to(0, -15); ctx.stroke()
        _poly(ctx, [(0, -19), (4, -12), (-4, -12)], fill_rgb=rgb)
    elif branch == "rocket_artillery":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.6)
        ctx.arc(0, 9, 14, math.pi, 0); ctx.stroke()
        for x in (-7, 0, 7):
            ctx.set_line_width(2.0); ctx.move_to(x, 4); ctx.line_to(x, -13); ctx.stroke()
            _poly(ctx, [(x, -17), (x + 3, -11), (x - 3, -11)], fill_rgb=rgb)
    elif branch == "airborne":
        ctx.arc(0, -3, 14, math.pi, 0); ctx.close_path()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.set_line_width(1.6)
        ctx.move_to(-12, -3); ctx.line_to(0, 11); ctx.stroke()
        ctx.move_to(12, -3); ctx.line_to(0, 11); ctx.stroke()
        ctx.arc(0, 12, 3, 0, math.tau); ctx.fill()
    elif branch == "engineer":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-16, -10, 32, 20); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.move_to(-11, 5); ctx.line_to(-11, -4); ctx.line_to(11, -4); ctx.line_to(11, 5); ctx.stroke()
        ctx.move_to(0, -4); ctx.line_to(0, 5); ctx.stroke()
    elif branch == "supply_depot":
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-14, -10, 28, 16); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.move_to(-14, -2); ctx.line_to(14, -2); ctx.set_line_width(1.8); ctx.stroke()
        ctx.arc(-8, 10, 3.5, 0, math.tau); ctx.fill()
        ctx.arc(8, 10, 3.5, 0, math.tau); ctx.fill()
    elif branch == "navy":
        ctx.set_source_rgb(*PAPER); ctx.arc(0, 0, 14, 0, math.tau); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.move_to(0, -8); ctx.line_to(0, 7); ctx.stroke()
        ctx.move_to(-7, 2); ctx.curve_to(-3, 9, 3, 9, 7, 2); ctx.stroke()
    elif branch == "air":
        ctx.set_source_rgb(*PAPER); ctx.arc(0, 0, 14, 0, math.tau); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        _poly(ctx, [(0, -10), (3, -2), (11, 1), (3, 3), (2, 9), (0, 7), (-2, 9), (-3, 3), (-11, 1), (-3, -2)], fill_rgb=rgb)

    # --- 4. MODERN & INFORMATION AGE ---
    elif branch == "missile":
        _poly(ctx, [(0, -17), (5, -6), (5, 10), (9, 14), (-9, 14), (-5, 10), (-5, -6)], fill_rgb=PAPER, stroke_rgb=rgb, lw=2.2)
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.8); ctx.move_to(0, -14); ctx.line_to(0, 12); ctx.stroke()
    elif branch == "air_defense":
        ctx.arc(0, 9, 15, math.pi, 0); ctx.close_path()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.stroke()
        ctx.move_to(0, 9); ctx.line_to(0, -16); ctx.stroke()
        _poly(ctx, [(0, -20), (5, -11), (-5, -11)], fill_rgb=rgb)
    elif branch == "radar":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.8)
        ctx.arc(2, -2, 13, math.pi * 0.4, math.pi * 1.15); ctx.stroke()
        ctx.set_line_width(2.0); ctx.move_to(-2, -2); ctx.line_to(12, -12); ctx.stroke()
        ctx.move_to(2, -12); ctx.line_to(7, -7); ctx.line_to(12, -14); ctx.stroke()
    elif branch == "helicopter":
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.6)
        ctx.move_to(-16, -8); ctx.line_to(16, -8); ctx.stroke()
        ctx.move_to(0, -8); ctx.line_to(0, 0); ctx.set_line_width(2.0); ctx.stroke()
        ctx.save(); ctx.translate(-3, 4); ctx.scale(10, 6); ctx.arc(0, 0, 1, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.move_to(7, 4); ctx.line_to(16, 4); ctx.stroke()
    elif branch == "drone":
        _poly(ctx, [(0, -15), (16, 10), (0, 4), (-16, 10)], fill_rgb=PAPER, stroke_rgb=rgb, lw=2.2)
        ctx.set_source_rgb(*rgb); ctx.arc(0, -2, 2.5, 0, math.tau); ctx.fill()
    elif branch == "carrier":
        _poly(ctx, [(-18, -6), (14, -8), (19, 0), (14, 8), (-18, 6)], fill_rgb=PAPER, stroke_rgb=rgb, lw=2.2)
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.0); ctx.set_dash([4, 2])
        ctx.move_to(-12, -4); ctx.line_to(12, 4); ctx.stroke(); ctx.set_dash([])
        ctx.rectangle(-4, -9, 8, 4); ctx.fill()
    elif branch == "submarine":
        ctx.save(); ctx.translate(0, 4); ctx.scale(17, 6); ctx.arc(0, 0, 1, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*PAPER); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()
        ctx.rectangle(-4, -7, 7, 7); ctx.fill()
        ctx.move_to(0, -7); ctx.line_to(0, -13); ctx.set_line_width(2.0); ctx.stroke()
    else:
        ctx.set_source_rgb(*PAPER); ctx.rectangle(-14, -10, 28, 20); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(2.2); ctx.stroke()

    ctx.restore()
