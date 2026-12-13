#!/usr/bin/env python3
"""
High-Definition Sculpted Polygonal 3D Humanoid Mesh Generator & Renderer.
Replaces blocky/square characters with smooth, anatomically contoured multi-polygon
3D sculptures (sculpted head, jawline, neck, sloping shoulders, contoured torso,
pleated flowing robes, articulated curved arms/hands, ceremonial staffs/flames,
and optional multi-blade feathered wings).

Supports:
  - Per-face 3D Lambert + Blinn-Phong specular + Fresnel golden rim shading
  - Seamless 3D Polygon Explosion Dispersion ('burst') where triangular facets
    shatter outward with spin and reassemble cleanly
  - Deep-Space Camera Flythrough ('flythrough') with dynamic 3D banking/dive
"""
import math
import cv2
import numpy as np

_MESH_CACHE = {}


def _hex_rgb(h: str):
    h = (h or "#F59E0B").lstrip("#")
    if len(h) != 6:
        return np.array([0.96, 0.68, 0.22], dtype=np.float32)
    return np.array([int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0], dtype=np.float32)


def _add_loft(verts_list, faces_list, colors_list, rings, col, closed_top=False, closed_bot=False):
    """
    Build a smooth lofted polygonal mesh from a list of 3D rings (each ring: list of (x,y,z) of equal length M).
    Triangulates every quad into 2 crisp triangles for clean explosion/shading.
    """
    n_rings = len(rings)
    m = len(rings[0])
    base = len(verts_list)
    for r in rings:
        for p in r:
            verts_list.append(p)
    for i in range(n_rings - 1):
        for j in range(m):
            jn = (j + 1) % m
            v00 = base + i * m + j
            v01 = base + i * m + jn
            v10 = base + (i + 1) * m + j
            v11 = base + (i + 1) * m + jn
            faces_list.append((v00, v01, v11))
            colors_list.append(col)
            faces_list.append((v00, v11, v10))
            colors_list.append(col)
    if closed_bot:
        c = np.mean(np.array(rings[0], dtype=np.float32), axis=0)
        ci = len(verts_list)
        verts_list.append((float(c[0]), float(c[1]), float(c[2])))
        for j in range(m):
            jn = (j + 1) % m
            faces_list.append((ci, base + jn, base + j))
            colors_list.append(col)
    if closed_top:
        c = np.mean(np.array(rings[-1], dtype=np.float32), axis=0)
        ci = len(verts_list)
        verts_list.append((float(c[0]), float(c[1]), float(c[2])))
        top_b = base + (n_rings - 1) * m
        for j in range(m):
            jn = (j + 1) % m
            faces_list.append((ci, top_b + j, top_b + jn))
            colors_list.append(col)


def _add_tube(verts_list, faces_list, colors_list, path_pts, radii, col, segs=10):
    """Build a smooth polygonal limb/staff tube along a 3D curve."""
    rings = []
    pts = [np.array(p, dtype=np.float32) for p in path_pts]
    for idx, p in enumerate(pts):
        if idx == 0:
            tang = pts[1] - pts[0]
        elif idx == len(pts) - 1:
            tang = pts[-1] - pts[-2]
        else:
            tang = pts[idx + 1] - pts[idx - 1]
        tn = np.linalg.norm(tang)
        tang = tang / tn if tn > 1e-6 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(tang[2]) < 0.85 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        u = np.cross(tang, ref)
        u /= max(1e-6, float(np.linalg.norm(u)))
        v = np.cross(tang, u)
        rad = radii[idx]
        ring = []
        for s in range(segs):
            ang = s * math.tau / segs
            q = p + (u * math.cos(ang) + v * math.sin(ang)) * rad
            ring.append((float(q[0]), float(q[1]), float(q[2])))
        rings.append(ring)
    _add_loft(verts_list, faces_list, colors_list, rings, col, closed_top=True, closed_bot=True)


def _add_sculpted_head(verts_list, faces_list, colors_list, cx, cy, cz, scale, skin_col, hair_col, has_beard=False, has_crown=False, gold_col=None):
    """Build an anatomically sculpted polygonal human head (cranium, cheeks, tapered chin, brow, optional beard/crown)."""
    segs = 14
    # Profile from chin (-1.0) to crown (+1.0): (y_off, rx, rz, z_shift)
    profile = [
        (-0.98, 0.24, 0.28, 0.06),  # chin tip
        (-0.74, 0.48, 0.56, 0.05),  # jawline
        (-0.42, 0.64, 0.72, 0.04),  # mouth / lower cheek
        (-0.08, 0.72, 0.78, 0.03),  # cheekbones
        (0.24, 0.74, 0.80, 0.01),   # brow / temples
        (0.58, 0.70, 0.78, -0.02),  # forehead
        (0.86, 0.52, 0.60, -0.03),  # upper cranium
        (1.02, 0.22, 0.26, -0.02),  # crown top
    ]
    rings = []
    for py, rx, rz, zs in profile:
        ring = []
        for s in range(segs):
            ang = s * math.tau / segs
            # Subtle nose ridge & facial contour on front (+z)
            front = max(0.0, math.sin(ang))
            nose_bump = (0.11 * (front ** 5)) if (-0.20 <= py <= 0.12) else 0.0
            jaw_taper = (1.0 - 0.14 * front) if (py < -0.5) else 1.0
            x = cx + math.cos(ang) * rx * jaw_taper * scale
            y = cy + py * scale
            z = cz + (math.sin(ang) * rz + zs + nose_bump) * scale
            ring.append((x, y, z))
        rings.append(ring)
    _add_loft(verts_list, faces_list, colors_list, rings, skin_col, closed_top=True, closed_bot=True)

    # Sculpted Persian prophet beard
    if has_beard:
        b_rings = []
        b_prof = [
            (-1.58, 0.10, 0.12, 0.36),
            (-1.30, 0.34, 0.32, 0.34),
            (-0.95, 0.54, 0.42, 0.30),
            (-0.62, 0.60, 0.40, 0.22),
        ]
        for py, rx, rz, zs in b_prof:
            ring = []
            for s in range(10):
                ang = s * math.tau / 10
                x = cx + math.cos(ang) * rx * scale
                y = cy + py * scale
                z = cz + (math.sin(ang) * rz + zs) * scale
                ring.append((x, y, z))
            b_rings.append(ring)
        _add_loft(verts_list, faces_list, colors_list, b_rings, hair_col, closed_top=True, closed_bot=True)

    # Royal Sassanian/Achaemenid ribbed crown or sacred halo diadem
    if has_crown and gold_col is not None:
        c_rings = []
        for py, r_mult in ((0.55, 0.78), (0.85, 0.86), (1.16, 0.96), (1.28, 0.82)):
            ring = []
            for s in range(14):
                ang = s * math.tau / 14
                flute = 1.0 + (0.08 if s % 2 == 0 else -0.04) * (1.0 if py > 0.9 else 0.2)
                x = cx + math.cos(ang) * r_mult * flute * scale
                y = cy + py * scale
                z = cz + math.sin(ang) * r_mult * flute * scale
                ring.append((x, y, z))
            c_rings.append(ring)
        _add_loft(verts_list, faces_list, colors_list, c_rings, gold_col, closed_top=True, closed_bot=False)


def _add_wing_pair(verts_list, faces_list, colors_list, cx, cy, cz, span, col_main, col_tip):
    """Build multi-layered sculpted polygonal feathered wings (zero squares)."""
    for side in (-1.0, 1.0):
        for tier, (y_off, len_mult, sweep, z_off, col) in enumerate((
            (0.08, 1.00, 0.24, -0.10, col_main),
            (-0.02, 0.86, 0.14, -0.13, col_tip),
            (-0.12, 0.68, 0.04, -0.16, col_main),
        )):
            # 6-segment tapered swept polygonal wing blade
            rings = []
            for k in range(7):
                u = k / 6.0
                wx = cx + side * (0.14 + u * span * len_mult)
                wy = cy + y_off + math.sin(u * math.pi * 0.72) * sweep - (u ** 2) * 0.12
                wz = cz + z_off - u * 0.14
                chord = (0.12 * (1.0 - 0.72 * u) + 0.025)
                thick = 0.028 * (1.0 - 0.6 * u)
                ring = [
                    (wx, wy + chord * 0.5, wz + thick),
                    (wx, wy + chord * 0.2, wz + thick * 1.3),
                    (wx, wy - chord * 0.5, wz),
                    (wx, wy - chord * 0.2, wz - thick),
                    (wx, wy + chord * 0.2, wz - thick),
                ]
                rings.append(ring)
            _add_loft(verts_list, faces_list, colors_list, rings, col, closed_top=True, closed_bot=True)


def _add_single_humanoid(
    verts_list, faces_list, colors_list,
    cx=0.0, cy=0.0, cz=0.0, scale=1.0,
    pose="prophet", robe_col=None, trim_col=None, skin_col=None,
    has_wings=False, has_beard=True, has_crown=False, has_staff=False, has_flame=False,
):
    """Assemble one complete high-definition sculpted polygonal humanoid figure."""
    robe = robe_col if robe_col is not None else np.array([0.92, 0.88, 0.78], dtype=np.float32)
    trim = trim_col if trim_col is not None else np.array([0.98, 0.76, 0.24], dtype=np.float32)
    skin = skin_col if skin_col is not None else np.array([0.92, 0.76, 0.64], dtype=np.float32)
    hair = np.array([0.22, 0.18, 0.16], dtype=np.float32)

    # 1. Flowing Pleated Robe + Contoured Anatomical Torso + Neck (16 radial segments!)
    segs = 16
    # (y, rx, rz, pleat_amp, color)
    body_prof = [
        (-0.82, 0.34, 0.26, 0.045, robe * 0.84),  # robe hem
        (-0.56, 0.28, 0.22, 0.035, robe * 0.90),  # lower knees
        (-0.26, 0.22, 0.18, 0.025, robe * 0.95),  # hips
        (-0.04, 0.16, 0.13, 0.012, trim),          # golden waist sash (Kushti!)
        (0.02,  0.17, 0.14, 0.010, trim),          # sash top
        (0.24,  0.24, 0.16, 0.010, robe),          # chest / ribcage
        (0.38,  0.29, 0.15, 0.008, robe * 1.04),   # sculpted sloping shoulders
        (0.45,  0.11, 0.10, 0.000, skin * 0.94),   # neck base
        (0.54,  0.085, 0.085, 0.000, skin),        # neck top
    ]
    # Build body in 3 color-banded loft sections so the golden Kushti sash pops crisply!
    sections = [
        (body_prof[0:4], robe),
        (body_prof[3:6], trim),
        (body_prof[5:8], robe),
        (body_prof[7:9], skin),
    ]
    for prof, scol in sections:
        rings = []
        for py, rx, rz, pamp, _ in prof:
            ring = []
            for s in range(segs):
                ang = s * math.tau / segs
                pleat = 1.0 + pamp * math.cos(ang * 8.0)
                x = cx + math.cos(ang) * rx * pleat * scale
                y = cy + py * scale
                z = cz + math.sin(ang) * rz * pleat * scale
                ring.append((x, y, z))
            rings.append(ring)
        _add_loft(verts_list, faces_list, colors_list, rings, scol, closed_top=False, closed_bot=(prof[0][0] < -0.8))

    # 2. Sculpted Polygonal Head
    _add_sculpted_head(
        verts_list, faces_list, colors_list,
        cx, cy + 0.68 * scale, cz + 0.01 * scale,
        scale=0.145 * scale, skin_col=skin, hair_col=hair,
        has_beard=has_beard, has_crown=has_crown, gold_col=trim,
    )

    # 3. Articulated Curved 3D Arms & Hands
    if pose == "blessing":
        r_arm = [(cx + 0.25*scale, cy + 0.36*scale, cz), (cx + 0.42*scale, cy + 0.24*scale, cz + 0.12*scale),
                 (cx + 0.48*scale, cy + 0.46*scale, cz + 0.24*scale), (cx + 0.44*scale, cy + 0.58*scale, cz + 0.28*scale)]
        l_arm = [(cx - 0.25*scale, cy + 0.36*scale, cz), (cx - 0.38*scale, cy + 0.16*scale, cz + 0.08*scale),
                 (cx - 0.30*scale, cy + 0.04*scale, cz + 0.22*scale), (cx - 0.22*scale, cy + 0.08*scale, cz + 0.28*scale)]
    elif pose == "arms_wide":
        r_arm = [(cx + 0.25*scale, cy + 0.36*scale, cz), (cx + 0.48*scale, cy + 0.38*scale, cz + 0.08*scale),
                 (cx + 0.68*scale, cy + 0.48*scale, cz + 0.14*scale), (cx + 0.78*scale, cy + 0.56*scale, cz + 0.16*scale)]
        l_arm = [(cx - 0.25*scale, cy + 0.36*scale, cz), (cx - 0.48*scale, cy + 0.38*scale, cz + 0.08*scale),
                 (cx - 0.68*scale, cy + 0.48*scale, cz + 0.14*scale), (cx - 0.78*scale, cy + 0.56*scale, cz + 0.16*scale)]
    elif pose == "holding_flame":
        r_arm = [(cx + 0.25*scale, cy + 0.36*scale, cz), (cx + 0.36*scale, cy + 0.16*scale, cz + 0.16*scale),
                 (cx + 0.18*scale, cy + 0.22*scale, cz + 0.32*scale), (cx + 0.08*scale, cy + 0.26*scale, cz + 0.36*scale)]
        l_arm = [(cx - 0.25*scale, cy + 0.36*scale, cz), (cx - 0.36*scale, cy + 0.16*scale, cz + 0.16*scale),
                 (cx - 0.18*scale, cy + 0.22*scale, cz + 0.32*scale), (cx - 0.08*scale, cy + 0.26*scale, cz + 0.36*scale)]
    else:  # "prophet" — right hand raised to heavens, left holding staff
        r_arm = [(cx + 0.25*scale, cy + 0.36*scale, cz), (cx + 0.44*scale, cy + 0.34*scale, cz + 0.12*scale),
                 (cx + 0.50*scale, cy + 0.58*scale, cz + 0.20*scale), (cx + 0.48*scale, cy + 0.74*scale, cz + 0.22*scale)]
        l_arm = [(cx - 0.25*scale, cy + 0.36*scale, cz), (cx - 0.40*scale, cy + 0.18*scale, cz + 0.10*scale),
                 (cx - 0.42*scale, cy + 0.10*scale, cz + 0.22*scale), (cx - 0.42*scale, cy + 0.14*scale, cz + 0.26*scale)]

    _add_tube(verts_list, faces_list, colors_list, r_arm, [0.075*scale, 0.062*scale, 0.048*scale, 0.038*scale], robe * 0.96, segs=8)
    _add_tube(verts_list, faces_list, colors_list, l_arm, [0.075*scale, 0.062*scale, 0.048*scale, 0.038*scale], robe * 0.96, segs=8)

    # 4. Ceremonial Staff / Sacred Ring / Floating Flame
    if has_staff:
        st_x, st_z = cx - 0.44 * scale, cz + 0.26 * scale
        _add_tube(
            verts_list, faces_list, colors_list,
            [(st_x, cy - 0.82*scale, st_z), (st_x, cy + 0.15*scale, st_z), (st_x, cy + 0.92*scale, st_z)],
            [0.022*scale, 0.024*scale, 0.032*scale], trim, segs=8,
        )
    if has_flame:
        fx, fy, fz = cx, cy + 0.38 * scale, cz + 0.38 * scale
        fl_rings = []
        for py, rad in ((0.0, 0.04), (0.08, 0.11), (0.18, 0.08), (0.30, 0.02)):
            fl_rings.append([(fx + math.cos(s*math.tau/10)*rad*scale, fy + py*scale, fz + math.sin(s*math.tau/10)*rad*scale) for s in range(10)])
        _add_loft(verts_list, faces_list, colors_list, fl_rings, np.array([1.0, 0.78, 0.22], dtype=np.float32), closed_top=True, closed_bot=True)

    # 5. Optional Sculpted Polygonal Feathered Wings
    if has_wings:
        _add_wing_pair(verts_list, faces_list, colors_list, cx, cy + 0.30*scale, cz, span=0.88*scale, col_main=trim, col_tip=np.array([0.98, 0.94, 0.82], dtype=np.float32))


def build_humanoid_mesh(archetype: str, accent_hex: str = "#F59E0B") -> dict:
    """
    Build & cache a high-definition sculpted polygonal 3D humanoid mesh.
    Returns {"verts": (V,3) float32, "faces": (F,3) int32, "fcol": (F,3) float32, "halo_xyz": (P,3), "halo_rgb": (P,3)}.
    """
    key = (archetype, accent_hex)
    if key in _MESH_CACHE:
        return _MESH_CACHE[key]

    accent = _hex_rgb(accent_hex)
    gold = np.array([0.98, 0.76, 0.26], dtype=np.float32)
    ivory = np.array([0.80, 0.76, 0.68], dtype=np.float32)
    cyan = np.array([0.36, 0.82, 0.98], dtype=np.float32)
    crimson = np.array([0.90, 0.24, 0.26], dtype=np.float32)
    obsidian = np.array([0.24, 0.16, 0.34], dtype=np.float32)

    verts, faces, fcols = [], [], []

    if archetype == "faravahar_sage":
        # Royal winged Persian sage emerging from golden cosmic ring
        _add_single_humanoid(
            verts, faces, fcols, cx=0.0, cy=-0.06, cz=0.0, scale=0.88,
            pose="blessing", robe_col=ivory, trim_col=gold, has_wings=True, has_beard=True, has_crown=True,
        )
        # Golden sacred ring around waist
        ring_pts = [(math.cos(k*math.tau/20)*0.44, -0.08 + math.sin(k*math.tau/20)*0.44, -0.04) for k in range(21)]
        _add_tube(verts, faces, fcols, ring_pts, [0.032]*21, gold, segs=8)

    elif archetype == "twin_spirits":
        # Spenta Mainyu (radiant ivory-gold winged figure) vs Angra Mainyu (dark obsidian-crimson figure)
        _add_single_humanoid(
            verts, faces, fcols, cx=-0.56, cy=-0.05, cz=0.06, scale=0.86,
            pose="arms_wide", robe_col=ivory, trim_col=gold, has_wings=True, has_beard=False, has_crown=True,
        )
        _add_single_humanoid(
            verts, faces, fcols, cx=0.56, cy=-0.05, cz=-0.06, scale=0.86,
            pose="arms_wide", robe_col=obsidian, trim_col=crimson,
            skin_col=np.array([0.42, 0.34, 0.44], dtype=np.float32),
            has_wings=True, has_beard=False, has_crown=False,
        )

    elif archetype == "first_humans":
        # Mashya & Mashyana — dual sculpted primal human figures standing side-by-side in harmony
        _add_single_humanoid(
            verts, faces, fcols, cx=-0.42, cy=-0.08, cz=0.04, scale=0.88,
            pose="holding_flame", robe_col=np.array([0.88, 0.80, 0.64], dtype=np.float32),
            trim_col=gold, has_beard=True, has_crown=False, has_flame=False,
        )
        _add_single_humanoid(
            verts, faces, fcols, cx=0.42, cy=-0.08, cz=-0.04, scale=0.84,
            pose="blessing", robe_col=np.array([0.92, 0.86, 0.78], dtype=np.float32),
            trim_col=accent, has_beard=False, has_crown=False, has_flame=False,
        )

    elif archetype == "gayomart":
        # Primordial radiant hero-giant Gayomart standing tall with sacred sun-staff
        _add_single_humanoid(
            verts, faces, fcols, cx=0.0, cy=-0.06, cz=0.0, scale=1.08,
            pose="prophet", robe_col=np.array([0.94, 0.86, 0.68], dtype=np.float32),
            trim_col=gold, has_beard=True, has_crown=True, has_staff=True,
        )

    elif archetype == "daena_angel":
        # Radiant celestial maiden / Fravashi guardian with luminous wings
        _add_single_humanoid(
            verts, faces, fcols, cx=0.0, cy=-0.06, cz=0.0, scale=0.96,
            pose="arms_wide", robe_col=np.array([0.84, 0.94, 1.0], dtype=np.float32),
            trim_col=cyan, has_wings=True, has_beard=False, has_crown=True,
        )

    elif archetype == "priest_ritual":
        # Mobed priest in pure white Sudreh & golden Kushti holding sacred flame
        _add_single_humanoid(
            verts, faces, fcols, cx=0.0, cy=-0.06, cz=0.0, scale=0.98,
            pose="holding_flame", robe_col=ivory, trim_col=gold,
            has_wings=False, has_beard=True, has_crown=False, has_flame=True,
        )

    else:  # "zarathustra" / "saoshyant" — Prophet Zarathustra raising light toward the heavens
        _add_single_humanoid(
            verts, faces, fcols, cx=0.0, cy=-0.06, cz=0.0, scale=1.02,
            pose="prophet", robe_col=ivory, trim_col=accent,
            has_wings=False, has_beard=True, has_crown=True, has_staff=True, has_flame=True,
        )

    verts_arr = np.array(verts, dtype=np.float32)
    faces_arr = np.array(faces, dtype=np.int32)
    fcol_arr = np.array(fcols, dtype=np.float32)

    # Precompute explosion vectors per face so 'burst' shatters smoothly in 3D
    rng = np.random.default_rng(abs(hash(archetype)) % (2**31))
    tri_centers = verts_arr[faces_arr].mean(axis=1)
    norms = np.linalg.norm(tri_centers, axis=1, keepdims=True) + 1e-4
    radial_dir = tri_centers / norms
    rand_dir = rng.normal(0.0, 0.55, tri_centers.shape).astype(np.float32)
    explode_vel = (radial_dir * rng.uniform(1.1, 2.5, (len(faces_arr), 1)) + rand_dir).astype(np.float32)

    # Generate accompanying fine luminous stardust aura around the sculpted figure
    n_halo = 2400
    h_th = rng.uniform(0, math.tau, n_halo)
    h_y = rng.uniform(-0.95, 1.05, n_halo)
    h_r = rng.uniform(0.38, 1.35, n_halo)
    halo_xyz = np.stack([np.cos(h_th) * h_r, h_y, np.sin(h_th) * h_r], axis=-1).astype(np.float32)
    halo_rgb = np.outer(np.ones(n_halo, dtype=np.float32), accent) * rng.uniform(0.65, 1.15, (n_halo, 1)).astype(np.float32)

    out = {
        "verts": verts_arr,
        "faces": faces_arr,
        "fcol": fcol_arr,
        "explode_vel": explode_vel,
        "halo_xyz": halo_xyz,
        "halo_rgb": np.clip(halo_rgb, 0.0, 1.0),
    }
    _MESH_CACHE[key] = out
    return out


def render_humanoid_mesh(
    buf_f: np.ndarray,
    mesh: dict,
    R: np.ndarray,
    cam_z: float,
    fov: float,
    W: int,
    H: int,
    explode_amt: float = 0.0,
    fade: float = 1.0,
    accent_rgb: np.ndarray | None = None,
):
    """
    Rasterize the high-definition sculpted polygonal 3D humanoid directly onto float32 RGB buffer
    using painter's-algorithm depth sort, dual-light Lambert + specular + Fresnel golden rim lighting.
    """
    if fade <= 0.02:
        return
    verts = mesh["verts"]
    faces = mesh["faces"]
    fcol = mesh["fcol"]

    # Transform vertices (with optional 3D shard explosion dispersion!)
    if explode_amt > 1e-4:
        # Per-face exploded triangles
        tris = verts[faces]  # (F, 3, 3)
        centers = tris.mean(axis=1, keepdims=True)
        # Spin each shard slightly as it flies outward
        ang = explode_amt * 2.4
        ca, sa = math.cos(ang), math.sin(ang)
        rel = tris - centers
        rx = rel[:, :, 0] * ca - rel[:, :, 2] * sa
        rz = rel[:, :, 0] * sa + rel[:, :, 2] * ca
        rel_rot = np.stack([rx, rel[:, :, 1], rz], axis=-1)
        tris_world = centers + rel_rot + mesh["explode_vel"][:, None, :] * (explode_amt * 1.45)
        tris_cam = tris_world @ R.T
    else:
        v_cam = verts @ R.T
        tris_cam = v_cam[faces]  # (F, 3, 3)

    # Depth in camera space
    dz = cam_z - tris_cam[:, :, 2]  # (F, 3)
    valid = np.all(dz > 0.35, axis=1)
    if not np.any(valid):
        return
    tris_cam = tris_cam[valid]
    dz = dz[valid]
    fcol_v = fcol[valid]

    # Compute 3D face normals in camera space
    e1 = tris_cam[:, 1] - tris_cam[:, 0]
    e2 = tris_cam[:, 2] - tris_cam[:, 0]
    normals = np.cross(e1, e2)
    n_len = np.linalg.norm(normals, axis=1, keepdims=True)
    ok = (n_len[:, 0] > 1e-7)
    tris_cam = tris_cam[ok]
    dz = dz[ok]
    fcol_v = fcol_v[ok]
    normals = normals[ok] / n_len[ok]

    # Flip normals facing away from camera so both sides of thin robes/wings shade cleanly
    view_dir = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    ndotv = normals[:, 2]
    flip_mask = ndotv < 0
    normals[flip_mask] = -normals[flip_mask]
    ndotv = np.abs(ndotv)

    # Studio key light + cool fill light + warm Fresnel rim glow
    l1 = np.array([0.48, 0.72, 0.50], dtype=np.float32); l1 /= np.linalg.norm(l1)
    l2 = np.array([-0.62, -0.25, 0.42], dtype=np.float32); l2 /= np.linalg.norm(l2)
    diff1 = np.maximum(0.0, normals @ l1)
    diff2 = np.maximum(0.0, normals @ l2) * 0.32
    half_v = l1 + view_dir; half_v /= np.linalg.norm(half_v)
    spec = np.power(np.maximum(0.0, normals @ half_v), 18.0) * 0.30
    fresnel = np.power(np.clip(1.0 - ndotv, 0.0, 1.0), 2.2) * 0.42

    rim_tint = accent_rgb if accent_rgb is not None else np.array([0.98, 0.76, 0.28], dtype=np.float32)
    shade = (0.24 + diff1 * 0.72 + diff2 * 0.85)[:, None]
    lit = fcol_v * shade + spec[:, None] * np.array([1.0, 0.96, 0.88], dtype=np.float32) + fresnel[:, None] * rim_tint
    lit = np.clip(lit * fade, 0.0, 1.0)

    # Project to 2D screen coordinates
    inv_z = fov / dz
    sx = W * 0.5 + tris_cam[:, :, 0] * inv_z
    sy = H * 0.53 - tris_cam[:, :, 1] * inv_z

    # Painter's algorithm: farthest triangles first
    z_mean = dz.mean(axis=1)
    order = np.argsort(-z_mean)

    canvas_u8 = np.zeros((H, W, 3), dtype=np.uint8)
    mask_u8 = np.zeros((H, W), dtype=np.uint8)
    col_u8 = (lit * 255.0).astype(np.uint8)

    for idx in order:
        pts2 = np.array([
            [int(sx[idx, 0]), int(sy[idx, 0])],
            [int(sx[idx, 1]), int(sy[idx, 1])],
            [int(sx[idx, 2]), int(sy[idx, 2])],
        ], dtype=np.int32)
        c = (int(col_u8[idx, 0]), int(col_u8[idx, 1]), int(col_u8[idx, 2]))
        cv2.fillConvexPoly(canvas_u8, pts2, c, lineType=cv2.LINE_AA)
        cv2.fillConvexPoly(mask_u8, pts2, 255, lineType=cv2.LINE_AA)

    # Blend shaded polygonal sculpture cleanly over the point-cloud buffer
    alpha = (mask_u8.astype(np.float32) * (1.0 / 255.0))[:, :, None] * min(1.0, fade)
    buf_f[:] = buf_f * (1.0 - alpha) + (canvas_u8.astype(np.float32) * (1.0 / 255.0)) * alpha


_HUMANOID_CLOUD_CACHE = {}


def sample_humanoid_pointcloud(
    archetype: str,
    accent_hex: str = "#F59E0B",
    num_points: int = 7800,
    seed: int = 42,
) -> dict:
    """
    Sample a high-definition glowing 3D point cloud directly from the sculpted
    anatomical polygonal humanoid mesh surface (area-weighted uniform barycentric
    sampling + directional 3D normal shading + delicate cosmic stardust aura).
    Zero blocky squares — crisp, unmistakable holographic human sculpture in pure point cloud!
    """
    key = (archetype, accent_hex, int(num_points), int(seed))
    if key in _HUMANOID_CLOUD_CACHE:
        return _HUMANOID_CLOUD_CACHE[key]

    mesh = build_humanoid_mesh(archetype, accent_hex=accent_hex)
    verts = mesh["verts"]
    faces = mesh["faces"]
    fcol = mesh["fcol"]

    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    e1 = v1 - v0
    e2 = v2 - v0
    cross = np.cross(e1, e2)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    # Slightly boost sampling weight on head & arms (upper body) so facial/crown details stay extra sharp
    tri_y = (v0[:, 1] + v1[:, 1] + v2[:, 1]) / 3.0
    detail_boost = np.where(tri_y > 0.35, 1.55, 1.0).astype(np.float32)
    weights = np.maximum(1e-7, areas * detail_boost)
    probs = weights / weights.sum()

    n_surf = int(num_points * 0.86)
    n_aura = num_points - n_surf
    rng = np.random.default_rng(seed)

    tri_idx = rng.choice(len(faces), size=n_surf, replace=True, p=probs)
    r1 = np.sqrt(rng.uniform(0.0, 1.0, n_surf).astype(np.float32))
    r2 = rng.uniform(0.0, 1.0, n_surf).astype(np.float32)
    w0 = (1.0 - r1)[:, None]
    w1 = (r1 * (1.0 - r2))[:, None]
    w2 = (r1 * r2)[:, None]

    surf_xyz = w0 * v0[tri_idx] + w1 * v1[tri_idx] + w2 * v2[tri_idx]

    # Pre-bake subtle 3D directional sculpture lighting into point RGB so contours pop in 3D
    n_vec = cross[tri_idx]
    n_len = np.linalg.norm(n_vec, axis=1, keepdims=True) + 1e-6
    n_unit = n_vec / n_len
    l_dir = np.array([0.45, 0.72, 0.52], dtype=np.float32)
    l_dir /= np.linalg.norm(l_dir)
    lit = 0.52 + 0.58 * np.abs(n_unit @ l_dir)
    surf_rgb = np.clip(fcol[tri_idx] * lit[:, None] * rng.uniform(0.92, 1.08, (n_surf, 1)).astype(np.float32), 0.0, 1.0)
    surf_sz = rng.uniform(0.85, 1.18, n_surf).astype(np.float32)

    # Delicate surrounding stardust aura
    halo_xyz = mesh["halo_xyz"]
    halo_rgb = mesh["halo_rgb"]
    h_idx = rng.integers(0, len(halo_xyz), size=n_aura)
    aura_xyz = halo_xyz[h_idx].astype(np.float32)
    aura_rgb = (halo_rgb[h_idx] * 0.72).astype(np.float32)
    aura_sz = rng.uniform(0.65, 1.05, n_aura).astype(np.float32)

    out = {
        "xyz": np.concatenate([surf_xyz, aura_xyz], axis=0).astype(np.float32),
        "rgb": np.concatenate([surf_rgb, aura_rgb], axis=0).astype(np.float32),
        "size": np.concatenate([surf_sz, aura_sz], axis=0).astype(np.float32),
    }
    _HUMANOID_CLOUD_CACHE[key] = out
    return out
