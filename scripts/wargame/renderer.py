"""
Layered PyCairo Wargame Board Renderer (Engine v2).
Integrates:
  - map_tiles.py: sharpened high-res basemaps & cropped regional theater tiles
  - vector_map.py: pure vector (`mapMode: "vector"`) & hybrid (`mapMode: "hybrid"`) geography
  - label_layout.py: auto-zoom clamped camera, icon de-clustering & zero-overlap screen-space labels
"""
import json
import math
from pathlib import Path
import cairo

from mg_toolkit import (
    W, H, hex_to_rgb, draw_text_centered,
    FONT_SANS_BOLD, FONT_SANS_REG
)
from .math_utils import (
    clamp, ease_out_cubic, sample_smooth_path, slice_polyline,
    build_tapered_ribbon, scale_polygon
)
from .soviet_symbols import draw_soviet_symbol
from .label_layout import (
    ScreenLabelPlacer, decluster_icons, draw_leader_line, compute_clamped_camera
)
from .vector_map import (
    DEFAULT_UKRAINE_BOUNDS, geo_to_board, draw_vector_geography, get_vector_province_labels
)

SOVIET_FACTION = {
    "red": "#C81E1E",
    "blue": "#1D4ED8",
    "gold": "#B45309",
    "green": "#15803D",
    "neutral": "#1F2937",
}

PALETTES = {
    "topo_day": {
        "bg": (0.910, 0.871, 0.784),
        "grid": (0.32, 0.28, 0.21, 0.20),
        "grid_lbl": (82, 70, 50, 220),
        "water_fill": (0.655, 0.776, 0.851),
        "water_stroke": (0.280, 0.480, 0.620),
        "river": (0.180, 0.490, 0.700),
        "river_bank": (0.550, 0.760, 0.890),
        "province": (0.28, 0.22, 0.16, 0.42),
        "prov_lbl": (75, 62, 46, 145),
        "m1": (0.835, 0.773, 0.639),
        "m2": (0.761, 0.678, 0.510),
        "m3": (0.651, 0.557, 0.388),
        "contour": (0.45, 0.34, 0.20, 0.52),
        "forest_fill": (0.525, 0.659, 0.447, 0.55),
        "forest_stroke": (0.329, 0.459, 0.267, 0.65),
        "road": (0.788, 0.592, 0.357),
        "rail": (0.231, 0.208, 0.176),
        "city_fill": (0.78, 0.24, 0.16),
        "city_stroke": (0.12, 0.10, 0.08),
        "city_bg": (0.98, 0.96, 0.91, 0.88),
        "label": (26, 22, 18, 255),
    },
    "topo_night": {
        "bg": (0.063, 0.098, 0.149),
        "grid": (0.58, 0.64, 0.72, 0.14),
        "grid_lbl": (148, 163, 184, 190),
        "water_fill": (0.045, 0.225, 0.345),
        "water_stroke": (0.220, 0.741, 0.973),
        "river": (0.220, 0.741, 0.973),
        "river_bank": (0.09, 0.38, 0.58),
        "province": (0.65, 0.74, 0.86, 0.28),
        "prov_lbl": (148, 163, 184, 130),
        "m1": (0.14, 0.19, 0.27),
        "m2": (0.21, 0.27, 0.36),
        "m3": (0.30, 0.37, 0.47),
        "contour": (0.58, 0.64, 0.72, 0.30),
        "forest_fill": (0.08, 0.50, 0.24, 0.30),
        "forest_stroke": (0.29, 0.87, 0.50, 0.40),
        "road": (0.58, 0.64, 0.72),
        "rail": (0.80, 0.84, 0.88),
        "city_fill": (0.95, 0.74, 0.08),
        "city_stroke": (0.996, 0.941, 0.541),
        "city_bg": (0.07, 0.10, 0.16, 0.86),
        "label": (241, 245, 249, 255),
    },
}

_BASEMAP_CACHE = {}
_ATLAS_CACHE = {}


def _load_atlas(cfg: dict, proj_root: Path):
    rel = cfg.get("vectorAtlas")
    if not rel:
        return None
    if rel not in _ATLAS_CACHE:
        ap = proj_root / rel
        _ATLAS_CACHE[rel] = json.loads(ap.read_text(encoding="utf-8")) if ap.exists() else None
    return _ATLAS_CACHE[rel]


def _trace_poly(ctx: cairo.Context, pts, closed: bool = True):
    if not pts:
        return
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if closed:
        ctx.close_path()


def _draw_map_layer(ctx: cairo.Context, cfg: dict, bw: float, bh: float, beat_f: float, impact: float, proj_root: Path, zoom: float):
    pal = PALETTES[cfg.get("mapTheme", "topo_day")]
    bounds = cfg.get("geoBounds", DEFAULT_UKRAINE_BOUNDS)
    map_mode = cfg.get("mapMode", "hybrid" if cfg.get("basemapImage") else "vector")
    inv_z = 1.0 / max(1.0, zoom)

    ctx.set_source_rgb(*pal["bg"])
    ctx.rectangle(0, 0, bw, bh); ctx.fill()

    # 1. Raster basemap (for hybrid / raster modes)
    bm = cfg.get("basemapImage")
    if bm and map_mode != "vector":
        bm_path = proj_root / "public" / bm
        if bm_path.exists():
            if str(bm_path) not in _BASEMAP_CACHE:
                _BASEMAP_CACHE[str(bm_path)] = cairo.ImageSurface.create_from_png(str(bm_path))
            surf = _BASEMAP_CACHE[str(bm_path)]
            ctx.save()
            ctx.scale(bw / max(1, surf.get_width()), bh / max(1, surf.get_height()))
            ctx.set_source_surface(surf, 0, 0)
            ctx.paint_with_alpha(0.92)
            ctx.restore()

    # 2. Vector geography (pure vector OR hybrid overlay)
    if map_mode in ("vector", "hybrid"):
        draw_vector_geography(ctx, pal, bounds, bw, bh, zoom, pure_vector=(map_mode == "vector"), atlas=_load_atlas(cfg, proj_root))

    # 3. Custom scene-specific terrain features
    for t in cfg.get("terrain", []):
        kind = t.get("kind")
        pts = [tuple(p) for p in t.get("points", [])]
        if not pts:
            continue
        if kind == "mountain":
            for factor, col_key in [(1.0, "m1"), (0.72, "m2"), (0.44, "m3")]:
                sp = scale_polygon(pts, factor)
                sm = sample_smooth_path(sp + [sp[0]], 8)
                _trace_poly(ctx, sm, True)
                ctx.set_source_rgb(*pal[col_key]); ctx.fill_preserve()
                ctx.set_source_rgba(*pal["contour"]); ctx.set_line_width(1.2 * inv_z); ctx.stroke()
        elif kind == "forest":
            sm = sample_smooth_path(pts + [pts[0]], 6)
            _trace_poly(ctx, sm, True)
            ctx.set_source_rgba(*pal["forest_fill"]); ctx.fill_preserve()
            ctx.set_source_rgba(*pal["forest_stroke"]); ctx.set_line_width(1.2 * inv_z); ctx.stroke()
        elif kind == "river":
            sm = sample_smooth_path(pts, 14)
            w = float(t.get("elevation", 7)) * (inv_z ** 0.6)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            _trace_poly(ctx, sm, False); ctx.set_source_rgb(*pal["river_bank"]); ctx.set_line_width(w + 2.5 * inv_z); ctx.stroke()
            _trace_poly(ctx, sm, False); ctx.set_source_rgb(*pal["river"]); ctx.set_line_width(w); ctx.stroke()
        elif kind == "railway":
            sm = sample_smooth_path(pts, 12)
            _trace_poly(ctx, sm, False); ctx.set_source_rgb(*pal["rail"]); ctx.set_line_width(2.2 * inv_z); ctx.stroke()
            _trace_poly(ctx, sm, False); ctx.set_source_rgb(*pal["bg"]); ctx.set_line_width(1.1 * inv_z)
            ctx.set_dash([5 * inv_z, 5 * inv_z]); ctx.stroke(); ctx.set_dash([])
        elif kind == "road":
            sm = sample_smooth_path(pts, 12)
            _trace_poly(ctx, sm, False); ctx.set_source_rgb(*pal["road"]); ctx.set_line_width(2.0 * inv_z); ctx.stroke()

    # 4. Real Lat/Lon coordinate grid
    if cfg.get("gridStyle", "latlon") in ("square", "latlon"):
        ctx.set_source_rgba(*pal["grid"]); ctx.set_line_width(0.9 * inv_z)
        ctx.set_dash([5 * inv_z, 5 * inv_z])
        for lon in range(int(math.ceil(bounds["lonW"])), int(bounds["lonE"]) + 1, 2):
            gx, _ = geo_to_board(bounds["latN"], float(lon), bounds, bw, bh)
            ctx.move_to(gx, 0); ctx.line_to(gx, bh); ctx.stroke()
        for lat in range(int(math.ceil(bounds["latS"])), int(bounds["latN"]) + 1, 1):
            _, gy = geo_to_board(float(lat), bounds["lonW"], bounds, bw, bh)
            ctx.move_to(0, gy); ctx.line_to(bw, gy); ctx.stroke()
        ctx.set_dash([])

    # 5. Control Zones & Assembly Areas
    for z in cfg.get("zones", []):
        pts = [tuple(p) for p in z.get("points", [])]
        if len(pts) < 3:
            continue
        rgb = hex_to_rgb(z.get("color", "#C81E1E"))
        sm = sample_smooth_path(pts + [pts[0]], 8) if z.get("isAssemblyArea") else pts
        _trace_poly(ctx, sm, True)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], z.get("opacity", 0.14)); ctx.fill_preserve()
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.68)
        ctx.set_line_width((2.4 if z.get("isAssemblyArea") else 1.6) * inv_z)
        if not z.get("isAssemblyArea"):
            ctx.set_dash([8 * inv_z, 5 * inv_z])
        ctx.stroke(); ctx.set_dash([])

    # 6. Frontlines (Soviet scalloped arcs)
    for fl in cfg.get("frontlines", []):
        sb = float(fl.get("startBeat", 1))
        eb = float(fl.get("endBeat", sb + 1.5))
        prog = ease_out_cubic(clamp((beat_f - sb) / max(0.1, eb - sb)))
        if prog <= 0.01:
            continue
        sm = sample_smooth_path([tuple(p) for p in fl.get("points", [])], 14)
        sliced, _, _ = slice_polyline(sm, prog)
        rgb = hex_to_rgb(fl.get("color", "#1D4ED8"))
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.92)
        ctx.set_line_width((3.0 + impact * 1.0) * inv_z)
        style = fl.get("style", "scalloped")
        if style == "scalloped" and len(sliced) >= 4:
            facing = int(fl.get("facing", 1))
            ctx.move_to(*sliced[0])
            step = 3
            for i in range(0, len(sliced) - step, step):
                a, b = sliced[i], sliced[min(len(sliced) - 1, i + step)]
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                dx, dy = b[0] - a[0], b[1] - a[1]
                ln = max(1.0, math.hypot(dx, dy))
                nx, ny = (-dy / ln) * (9.0 * inv_z) * facing, (dx / ln) * (9.0 * inv_z) * facing
                ctx.curve_to(mx + nx, my + ny, mx + nx, my + ny, b[0], b[1])
            ctx.stroke()
        else:
            if style == "dashed":
                ctx.set_dash([10 * inv_z, 6 * inv_z])
            _trace_poly(ctx, sliced, False); ctx.stroke(); ctx.set_dash([])


def _draw_arrow_geometry_layer(ctx: cairo.Context, cfg: dict, beat_f: float, impact: float, frame: int, zoom: float):
    inv_z = 1.0 / max(1.0, zoom)
    label_requests = []
    for arrow in cfg.get("arrows", []):
        sb, eb = float(arrow.get("startBeat", 1)), float(arrow.get("endBeat", 3))
        prog = ease_out_cubic(clamp((beat_f - sb) / max(0.1, eb - sb)))
        if prog <= 0.01:
            continue
        sm = sample_smooth_path([tuple(p) for p in arrow.get("points", [])], 22)
        sliced, tip, ang = slice_polyline(sm, prog)
        if len(sliced) < 2:
            continue
        kind = arrow.get("kind", "attack")
        rgb = hex_to_rgb(arrow.get("color", "#C81E1E"))
        base_w = float(arrow.get("width", 13 if kind == "attack" else (10 if kind == "flank" else 5.5)))
        aw = base_w * (inv_z ** 0.72)
        hs = aw * 1.55 + impact * 2.0 * inv_z

        if kind in ("attack", "flank", "counterattack"):
            ribbon = build_tapered_ribbon(sliced, aw * 0.28, aw * 0.62)
            _trace_poly(ctx, ribbon, True)
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.86); ctx.fill_preserve()
            ctx.set_source_rgb(0.118, 0.106, 0.094); ctx.set_line_width(1.4 * inv_z); ctx.stroke()
            _trace_poly(ctx, sliced, False)
            ctx.set_source_rgba(1, 1, 1, 0.34 + impact * 0.28); ctx.set_line_width(1.2 * inv_z); ctx.stroke()
        else:
            if kind == "feint":
                ctx.set_dash([11 * inv_z, 6 * inv_z])
            elif kind == "retreat":
                ctx.set_dash([7 * inv_z, 5 * inv_z])
            elif kind == "supply":
                ctx.set_dash([4 * inv_z, 8 * inv_z], -frame * 1.3 * inv_z)
            _trace_poly(ctx, sliced, False)
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.92); ctx.set_line_width(aw); ctx.stroke()
            ctx.set_dash([])

        ctx.save(); ctx.translate(*tip); ctx.rotate(ang)
        head = [(hs * 0.65, 0), (-hs * 0.45, -hs * 0.55), (-hs * 0.22, 0), (-hs * 0.45, hs * 0.55)]
        _trace_poly(ctx, head, True)
        ctx.set_source_rgb(*rgb); ctx.fill_preserve()
        ctx.set_source_rgb(0.118, 0.106, 0.094); ctx.set_line_width(1.2 * inv_z); ctx.stroke()
        ctx.restore()

        if arrow.get("label") and prog > 0.45:
            mx, my = sliced[len(sliced) // 2]
            label_requests.append((mx, my, arrow["label"], rgb))
    return label_requests


def _draw_hud_layer(ctx: cairo.Context, cfg: dict, vx: float, vy: float, vw: float, vh: float, impact: float):
    scale_km = int(cfg.get("scaleKm", 40))
    sx, sy = vx + 16, vy + vh - 34
    ctx.set_source_rgba(0.06, 0.09, 0.16, 0.80); ctx.rectangle(sx, sy, 146, 26); ctx.fill()
    ctx.set_source_rgb(0.97, 0.98, 0.99); ctx.rectangle(sx + 8, sy + 14, 44, 5); ctx.fill()
    ctx.set_source_rgb(0.39, 0.45, 0.55); ctx.rectangle(sx + 52, sy + 14, 44, 5); ctx.fill()
    draw_text_centered(ctx, f"0    {scale_km // 2}    {scale_km} km", sx + 54, sy + 8, 9, (226, 232, 240, 255), FONT_SANS_BOLD)
    draw_text_centered(ctx, "N▲", sx + 128, sy + 13, 11, (250, 204, 21, 255), FONT_SANS_BOLD)

    if cfg.get("phase"):
        ctx.set_source_rgba(0.08, 0.07, 0.05, 0.88); ctx.rectangle(vx + 14, vy + 12, 275, 28); ctx.fill()
        ctx.set_source_rgb(0.78, 0.12, 0.12); ctx.rectangle(vx + 14, vy + 12, 4, 28); ctx.fill()
        draw_text_centered(ctx, cfg["phase"], vx + 26, vy + 26, 14, (248, 244, 234, 255), FONT_SANS_BOLD, align="left")

    if cfg.get("turnLabel"):
        ctx.set_source_rgba(0.08, 0.07, 0.05, 0.86); ctx.rectangle(vx + vw - 216, vy + 12, 202, 26); ctx.fill()
        ctx.set_source_rgba(0.98, 0.80, 0.08, 0.55); ctx.set_line_width(1.2); ctx.rectangle(vx + vw - 216, vy + 12, 202, 26); ctx.stroke()
        draw_text_centered(ctx, cfg["turnLabel"], vx + vw - 115, vy + 25, 13, (253, 224, 71, 255), FONT_SANS_BOLD)

    fr = cfg.get("forceRatio")
    if fr:
        fx, fy, fw, fh = vx + vw - 318, vy + vh - 46, 304, 38
        ctx.set_source_rgba(0.08, 0.07, 0.05, 0.88); ctx.rectangle(fx, fy, fw, fh); ctx.fill()
        tot = max(1.0, float(fr["leftValue"]) + float(fr["rightValue"]))
        lp = float(fr["leftValue"]) / tot
        draw_text_centered(ctx, f"{fr['leftLabel']}: {fr['leftValue']}", fx + 10, fy + 11, 11, (252, 165, 165, 255), FONT_SANS_BOLD, align="left")
        draw_text_centered(ctx, f"{fr['rightLabel']}: {fr['rightValue']}", fx + fw - 10, fy + 11, 11, (147, 197, 253, 255), FONT_SANS_BOLD, align="right")
        bx, by, bw_bar = fx + 10, fy + 24, fw - 20
        ctx.set_source_rgb(*hex_to_rgb(fr["leftColor"])); ctx.rectangle(bx, by, bw_bar * lp, 7); ctx.fill()
        ctx.set_source_rgb(*hex_to_rgb(fr["rightColor"])); ctx.rectangle(bx + bw_bar * lp, by, bw_bar * (1 - lp), 7); ctx.fill()


def render_wargame_board(ctx: cairo.Context, cfg: dict, st: dict, proj_root: Path):
    """Render complete Wargame Board (Engine v2) with vector map + zero-overlap screen-space layout."""
    vx, vy, vw, vh = 56.0, 134.0, W - 112.0, H - 196.0
    bw = float(cfg.get("boardWidth", 1000.0))
    bh = float(cfg.get("boardHeight", 560.0))
    beat_f, impact, progress, frame = st["beat_f"], st["impact"], st["progress"], st["frame"]
    pal = PALETTES[cfg.get("mapTheme", "topo_day")]
    is_night = cfg.get("mapTheme", "topo_day") == "topo_night"
    bounds = cfg.get("geoBounds", DEFAULT_UKRAINE_BOUNDS)

    ctx.save()
    ctx.rectangle(vx, vy, vw, vh)
    ctx.clip()

    sx, sy = vw / bw, vh / bh
    zoom, fx, fy = compute_clamped_camera(cfg, bw, bh, progress)

    def w2s(wx: float, wy: float):
        return (
            vx + ((wx - fx) * zoom + bw / 2.0) * sx,
            vy + ((wy - fy) * zoom + bh / 2.0) * sy,
        )

    # 1. World-space layers
    ctx.save()
    ctx.translate(vx, vy)
    ctx.scale(sx, sy)
    ctx.translate(bw / 2, bh / 2)
    ctx.scale(zoom, zoom)
    ctx.translate(-fx, -fy)

    _draw_map_layer(ctx, cfg, bw, bh, beat_f, impact, proj_root, zoom)
    arrow_labels = _draw_arrow_geometry_layer(ctx, cfg, beat_f, impact, frame, zoom)
    ctx.restore()

    # 2. Screen-space zero-overlap layout engine
    placer = ScreenLabelPlacer(vx, vy, vw, vh)
    placer.reserve(vx + 10, vy + 8, vx + 296, vy + 46)
    placer.reserve(vx + vw - 222, vy + 8, vx + vw - 10, vy + 44)
    placer.reserve(vx + 10, vy + vh - 40, vx + 168, vy + vh - 4)
    if cfg.get("forceRatio"):
        placer.reserve(vx + vw - 324, vy + vh - 52, vx + vw - 10, vy + vh - 4)

    # Province watermarks in screen space
    if cfg.get("mapMode", "hybrid") in ("vector", "hybrid"):
        for pname, (px, py) in get_vector_province_labels(bounds, bw, bh, atlas=_load_atlas(cfg, proj_root)):
            spx, spy = w2s(px, py)
            if vx + 40 < spx < vx + vw - 40 and vy + 40 < spy < vy + vh - 40:
                draw_text_centered(ctx, pname, spx, spy, 12, pal["prov_lbl"], FONT_SANS_BOLD)

    # 3. City / Fortress Markers
    city_label_jobs = []
    for t in cfg.get("terrain", []):
        kind = t.get("kind")
        if kind in ("city", "fortress") and t.get("points"):
            cx, cy = w2s(*t["points"][0])
            if not (vx - 20 <= cx <= vx + vw + 20 and vy - 20 <= cy <= vy + vh + 20):
                continue
            if kind == "fortress":
                _trace_poly(ctx, [(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)], True)
                ctx.set_source_rgb(*pal["city_fill"]); ctx.fill_preserve()
                ctx.set_source_rgb(*pal["city_stroke"]); ctx.set_line_width(1.8); ctx.stroke()
            else:
                ctx.set_source_rgb(*pal["city_fill"]); ctx.arc(cx, cy, 4.5, 0, math.tau); ctx.fill_preserve()
                ctx.set_source_rgb(*pal["city_stroke"]); ctx.set_line_width(1.5); ctx.stroke()
            placer.reserve(cx - 10, cy - 10, cx + 10, cy + 10)
            if t.get("label"):
                city_label_jobs.append((cx, cy, t["label"], kind == "fortress"))

    # 4. Combat Effects
    combat_label_jobs = []
    for ev in cfg.get("events", []):
        sb = float(ev.get("startBeat", 1))
        eb = float(ev.get("endBeat", 999))
        if beat_f < sb or beat_f > eb:
            continue
        age = clamp((beat_f - sb) / 2.0)
        ex, ey = w2s(*ev["position"])
        if not (vx - 40 <= ex <= vx + vw + 40 and vy - 40 <= ey <= vy + vh + 40):
            continue
        r = min(44.0, float(ev.get("radius", 34)))
        kind = ev.get("kind", "clash")
        col_hex = "#C81E1E" if kind in ("clash", "encirclement") else ("#F97316" if kind == "barrage" else "#EAB308")
        rgb = hex_to_rgb(col_hex)

        ctx.save(); ctx.translate(ex, ey)
        if kind == "clash":
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.22 + impact * 0.20)
            ctx.arc(0, 0, r * (0.42 + impact * 0.45), 0, math.tau); ctx.fill()
            ctx.rotate(math.radians((frame * 2) % 360))
            pts = [(0, -17), (5, -5), (17, -5), (7, 3), (11, 16), (0, 8), (-11, 16), (-7, 3), (-17, -5), (-5, -5)]
            _trace_poly(ctx, pts, True)
            ctx.set_source_rgb(0.98, 0.80, 0.08); ctx.fill_preserve()
            ctx.set_source_rgb(0.78, 0.12, 0.12); ctx.set_line_width(1.8); ctx.stroke()
        elif kind == "barrage":
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.14); ctx.arc(0, 0, r * 0.85, 0, math.tau); ctx.fill_preserve()
            ctx.set_source_rgb(*rgb); ctx.set_line_width(1.8); ctx.set_dash([5, 4]); ctx.stroke(); ctx.set_dash([])
            for k in range(4):
                a = k * 1.57 + frame * 0.08
                ctx.set_source_rgba(0.98, 0.45, 0.09, 0.78)
                ctx.arc(math.cos(a) * r * 0.4, math.sin(a) * r * 0.4, 4 + impact * 5, 0, math.tau); ctx.fill()
        elif kind == "encirclement":
            ctx.rotate(math.radians((frame * 0.8) % 360))
            rr = r * (1.22 - ease_out_cubic(age) * 0.22)
            ctx.set_source_rgba(0.78, 0.12, 0.12, 0.12); ctx.arc(0, 0, rr, 0, math.tau); ctx.fill_preserve()
            ctx.set_source_rgb(0.78, 0.12, 0.12); ctx.set_line_width(3.0); ctx.set_dash([10, 5]); ctx.stroke(); ctx.set_dash([])
        elif kind == "capture":
            ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 1.0 - age * 0.55); ctx.set_line_width(2.5)
            ctx.arc(0, 0, r * ease_out_cubic(age), 0, math.tau); ctx.stroke()
            ctx.set_source_rgb(*rgb); ctx.set_line_width(2.4); ctx.move_to(0, 10); ctx.line_to(0, -15); ctx.stroke()
            _trace_poly(ctx, [(0, -15), (15, -10), (0, -4)], True); ctx.fill()
        ctx.restore()
        if ev.get("label"):
            combat_label_jobs.append((ex, ey, r, ev["label"], rgb))

    # 5. Unit Icons with De-clustering
    unit_items = []
    for u in cfg.get("units", []):
        wx, wy = u["position"]
        if u.get("movePath") and len(u["movePath"]) >= 2:
            sb = float(u.get("moveStartBeat", 1))
            eb = float(u.get("moveEndBeat", sb + 3))
            t = ease_out_cubic(clamp((beat_f - sb) / max(0.1, eb - sb)))
            sm = sample_smooth_path([tuple(p) for p in u["movePath"]], 14)
            _, (wx, wy), _ = slice_polyline(sm, max(0.001, t))
        ux, uy = w2s(wx, wy)
        if vx - 30 <= ux <= vx + vw + 30 and vy - 30 <= uy <= vy + vh + 30:
            unit_items.append({"u": u, "ax": ux, "ay": uy, "x": ux, "y": uy})

    decluster_icons(unit_items, vx, vy, vw, vh, min_sep=48.0, iterations=8)

    unit_label_jobs = []
    for item in unit_items:
        u = item["u"]
        x, y = item["x"], item["y"]
        faction = u.get("faction", "red")
        col = SOVIET_FACTION.get(faction, "#1F2937")
        if is_night and faction == "neutral":
            col = "#F59E0B"
        rgb = hex_to_rgb(col)

        draw_leader_line(ctx, item["ax"], item["ay"], x, y, rgb)
        ctx.save(); ctx.translate(x, y); ctx.scale(0.92, 0.92)
        draw_soviet_symbol(ctx, u["branch"], rgb, float(u.get("headingDeg", 0.0)))
        ctx.restore()

        if u.get("strength") is not None:
            st_ratio = clamp(float(u["strength"]) / 100.0)
            ctx.set_source_rgba(0.06, 0.09, 0.16, 0.88)
            ctx.rectangle(x - 16, y + 15, 32, 4.0); ctx.fill()
            ctx.set_source_rgb(*rgb)
            ctx.rectangle(x - 16, y + 15, 32 * st_ratio, 4.0); ctx.fill()

        placer.reserve(x - 18, y - 16, x + 18, y + 21)
        if u.get("code"):
            unit_label_jobs.append((x, y, u["code"], rgb))

    # 6. Zero-Overlap Labels (Priority: Units -> Combat -> Cities -> Arrows)
    for ux, uy, code, rgb in unit_label_jobs:
        bw_lbl = max(46, len(code) * 10.5 + 14)
        bh_lbl = 17.0
        prefs = [
            (0, -28), (0, 31), (bw_lbl / 2 + 22, 0), (-bw_lbl / 2 - 22, 0),
            (bw_lbl / 2 + 16, -24), (-bw_lbl / 2 - 16, -24),
            (bw_lbl / 2 + 16, 26), (-bw_lbl / 2 - 16, 26),
            (0, -50), (0, 52),
        ]
        lx, ly = placer.place(ux, uy, bw_lbl, bh_lbl, prefs)
        draw_leader_line(ctx, ux, uy, lx, ly, rgb)
        ctx.set_source_rgba(0.98, 0.97, 0.94, 0.94) if not is_night else ctx.set_source_rgba(0.07, 0.10, 0.16, 0.92)
        ctx.rectangle(lx - bw_lbl / 2, ly - bh_lbl / 2, bw_lbl, bh_lbl); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.3); ctx.stroke()
        txt_col = (*[int(c * 255) for c in rgb], 255) if not is_night else (248, 250, 252, 255)
        draw_text_centered(ctx, code, lx, ly, 10, txt_col, FONT_SANS_BOLD)

    for ex, ey, r, lbl, rgb in combat_label_jobs:
        bw_lbl = max(56, len(lbl) * 10.5 + 14)
        bh_lbl = 18.0
        prefs = [
            (0, r * 0.7 + 16), (0, -r * 0.7 - 16),
            (bw_lbl / 2 + r * 0.6 + 10, 0), (-bw_lbl / 2 - r * 0.6 - 10, 0),
            (0, r * 0.7 + 38), (0, -r * 0.7 - 38),
        ]
        lx, ly = placer.place(ex, ey, bw_lbl, bh_lbl, prefs)
        draw_leader_line(ctx, ex, ey, lx, ly, rgb)
        ctx.set_source_rgba(0.09, 0.08, 0.06, 0.90)
        ctx.rectangle(lx - bw_lbl / 2, ly - bh_lbl / 2, bw_lbl, bh_lbl); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.2); ctx.stroke()
        draw_text_centered(ctx, lbl, lx, ly, 10, (254, 240, 138, 255), FONT_SANS_BOLD)

    for cx, cy, cname, is_fort in city_label_jobs:
        bw_lbl = max(40, len(cname) * 11 + 12)
        bh_lbl = 17.0
        prefs = [
            (0, 19), (0, -19), (bw_lbl / 2 + 14, 0), (-bw_lbl / 2 - 14, 0),
            (bw_lbl / 2 + 12, 16), (-bw_lbl / 2 - 12, 16),
            (0, 38), (0, -38),
        ]
        lx, ly = placer.place(cx, cy, bw_lbl, bh_lbl, prefs)
        draw_leader_line(ctx, cx, cy, lx, ly, pal["city_stroke"])
        ctx.set_source_rgba(*pal["city_bg"])
        ctx.rectangle(lx - bw_lbl / 2, ly - bh_lbl / 2, bw_lbl, bh_lbl); ctx.fill()
        if is_fort:
            ctx.set_source_rgba(*pal["city_fill"], 0.75); ctx.set_line_width(1.0)
            ctx.rectangle(lx - bw_lbl / 2, ly - bh_lbl / 2, bw_lbl, bh_lbl); ctx.stroke()
        draw_text_centered(ctx, cname, lx, ly, 11, pal["label"], FONT_SANS_BOLD)

    for mx, my, albl, rgb in arrow_labels:
        ax, ay = w2s(mx, my)
        if not (vx + 20 < ax < vx + vw - 20 and vy + 20 < ay < vy + vh - 20):
            continue
        bw_lbl = max(56, len(albl) * 10 + 14)
        bh_lbl = 17.0
        lx, ly = placer.place(ax, ay, bw_lbl, bh_lbl)
        draw_leader_line(ctx, ax, ay, lx, ly, rgb)
        ctx.set_source_rgba(0.08, 0.07, 0.05, 0.86)
        ctx.rectangle(lx - bw_lbl / 2, ly - bh_lbl / 2, bw_lbl, bh_lbl); ctx.fill_preserve()
        ctx.set_source_rgb(*rgb); ctx.set_line_width(1.1); ctx.stroke()
        draw_text_centered(ctx, albl, lx, ly, 10, (248, 244, 234, 255), FONT_SANS_BOLD)

    _draw_hud_layer(ctx, cfg, vx, vy, vw, vh, impact)
    ctx.restore()

    ctx.set_source_rgba(0.97, 0.96, 0.92, 0.30); ctx.set_line_width(2.0)
    ctx.rectangle(vx, vy, vw, vh); ctx.stroke()
