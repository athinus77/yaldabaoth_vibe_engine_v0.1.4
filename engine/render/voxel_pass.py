"""GPU Instanced HD Watertight Voxel Pass & Greedy Meshing Utility."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np


def _mat4_bytes(m: np.ndarray) -> bytes:
    return np.ascontiguousarray(m.T, dtype=np.float32).tobytes()


# 24 vertices (4 per face x 6 faces) + 36 indices for crisp per-face normals
_CUBE_VERTICES = np.array([
    # +X (right)
    0.5, -0.5, -0.5,  1,  0,  0,
    0.5,  0.5, -0.5,  1,  0,  0,
    0.5,  0.5,  0.5,  1,  0,  0,
    0.5, -0.5,  0.5,  1,  0,  0,
    # -X (left)
   -0.5, -0.5,  0.5, -1,  0,  0,
   -0.5,  0.5,  0.5, -1,  0,  0,
   -0.5,  0.5, -0.5, -1,  0,  0,
   -0.5, -0.5, -0.5, -1,  0,  0,
    # +Y (top)
   -0.5,  0.5, -0.5,  0,  1,  0,
   -0.5,  0.5,  0.5,  0,  1,  0,
    0.5,  0.5,  0.5,  0,  1,  0,
    0.5,  0.5, -0.5,  0,  1,  0,
    # -Y (bottom)
   -0.5, -0.5,  0.5,  0, -1,  0,
   -0.5, -0.5, -0.5,  0, -1,  0,
    0.5, -0.5, -0.5,  0, -1,  0,
    0.5, -0.5,  0.5,  0, -1,  0,
    # +Z (front)
   -0.5, -0.5,  0.5,  0,  0,  1,
    0.5, -0.5,  0.5,  0,  0,  1,
    0.5,  0.5,  0.5,  0,  0,  1,
   -0.5,  0.5,  0.5,  0,  0,  1,
    # -Z (back)
    0.5, -0.5, -0.5,  0,  0, -1,
   -0.5, -0.5, -0.5,  0,  0, -1,
   -0.5,  0.5, -0.5,  0,  0, -1,
    0.5,  0.5, -0.5,  0,  0, -1,
], dtype=np.float32)

_CUBE_INDICES = np.array([
    0, 1, 2, 0, 2, 3,
    4, 5, 6, 4, 6, 7,
    8, 9, 10, 8, 10, 11,
    12, 13, 14, 12, 14, 15,
    16, 17, 18, 16, 18, 19,
    20, 21, 22, 20, 22, 23,
], dtype=np.int32)

_VOXEL_VERT = """
#version 330 core
in vec3 in_pos;
in vec3 in_norm;
in vec3 in_inst_pos;
in vec3 in_inst_col;
in float in_inst_ao;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform mat4 u_light_vp;
uniform float u_voxel_size;

out vec3 v_world_pos;
out vec3 v_world_norm;
out vec3 v_local_norm;
out vec3 v_color;
out float v_ao;
out vec4 v_light_space;

void main() {
    // 1.035x micro-overlap eliminates sub-pixel seam cracks on adjacent blocks
    vec3 local = in_pos * (u_voxel_size * 1.035) + in_inst_pos;
    vec4 wp = u_model * vec4(local, 1.0);
    v_world_pos = wp.xyz;
    v_world_norm = normalize(mat3(u_model) * in_norm);
    v_local_norm = in_norm;
    v_color = in_inst_col;
    v_ao = in_inst_ao;
    v_light_space = u_light_vp * wp;
    gl_Position = u_proj * u_view * wp;
}
"""

_VOXEL_FRAG = """
#version 330 core
in vec3 v_world_pos;
in vec3 v_world_norm;
in vec3 v_local_norm;
in vec3 v_color;
in float v_ao;
in vec4 v_light_space;

uniform vec3 u_cam_pos;
uniform vec3 u_dir_dir;
uniform vec3 u_dir_col;
uniform float u_dir_int;
uniform vec3 u_hemi_sky;
uniform vec3 u_hemi_gnd;
uniform float u_hemi_int;

uniform int u_point_count;
uniform vec3 u_pt_pos[16];
uniform vec3 u_pt_col[16];
uniform float u_pt_int[16];
uniform float u_pt_rad[16];

layout(std140) uniform LightBlock {
    vec4 u_ubo_dir_dir_int;
    vec4 u_ubo_dir_col;
    vec4 u_ubo_pt_data[32];
};

uniform int u_spot_count;
uniform vec3 u_sp_pos[8];
uniform vec3 u_sp_dir[8];
uniform vec3 u_sp_col[8];
uniform float u_sp_int[8];
uniform float u_sp_rad[8];
uniform float u_sp_cos_in[8];
uniform float u_sp_cos_out[8];

uniform int u_style_mode; // 0=PBR_SACRED, 1=TOON_CEL, 2=HOLOGRAM, 3=BLUEPRINT
uniform float u_emissive;
uniform float u_time;

uniform int u_has_shadow;
uniform sampler2D u_shadow_map;

out vec4 f_color;

float calc_shadow(vec4 ls_pos, vec3 N, vec3 L) {
    if (u_has_shadow == 0) return 0.0;
    vec3 proj = ls_pos.xyz / max(ls_pos.w, 0.0001);
    proj = proj * 0.5 + 0.5;
    if (proj.z > 1.0 || proj.x < 0.0 || proj.x > 1.0 || proj.y < 0.0 || proj.y > 1.0)
        return 0.0;
    float bias = max(0.004 * (1.0 - dot(N, L)), 0.0012);
    float shadow = 0.0;
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    for (int x = -1; x <= 1; ++x) {
        for (int y = -1; y <= 1; ++y) {
            float pcf_d = texture(u_shadow_map, proj.xy + vec2(x, y) * texel).r;
            shadow += (proj.z - bias > pcf_d) ? 1.0 : 0.0;
        }
    }
    return shadow / 9.0;
}

void main() {
    vec3 N = normalize(v_world_norm);
    vec3 V = normalize(u_cam_pos - v_world_pos);

    // Classic v6.2 three-face directional shading blend for crisp Minecraft readability
    float face_w = 0.96;
    if (v_local_norm.y > 0.5) face_w = 1.15;
    else if (v_local_norm.y < -0.5) face_w = 0.65;
    else if (abs(v_local_norm.x) > 0.5) face_w = 0.78;

    vec3 base = v_color * v_ao * face_w;
    vec3 hemi = mix(u_hemi_gnd, u_hemi_sky, N.y * 0.5 + 0.5) * u_hemi_int;

    vec3 L_dir = normalize(-u_dir_dir);
    float diff_dir = max(dot(N, L_dir), 0.0);
    if (u_style_mode == 1) {
        diff_dir = diff_dir > 0.65 ? 1.0 : (diff_dir > 0.25 ? 0.55 : 0.2);
    }
    float sh = calc_shadow(v_light_space, N, L_dir);
    vec3 lit = base * (hemi + (1.0 - sh) * u_dir_col * u_dir_int * diff_dir);

    for (int i = 0; i < u_point_count; ++i) {
        vec3 dvec = u_pt_pos[i] - v_world_pos;
        float dist = length(dvec);
        if (dist < u_pt_rad[i]) {
            vec3 L = dvec / max(dist, 0.0001);
            float ndl = max(dot(N, L), 0.0);
            float att = clamp(1.0 - dist / u_pt_rad[i], 0.0, 1.0);
            att = att * att * u_pt_int[i];
            lit += base * u_pt_col[i] * ndl * att;
        }
    }

    for (int i = 0; i < u_spot_count; ++i) {
        vec3 dvec = u_sp_pos[i] - v_world_pos;
        float dist = length(dvec);
        if (dist < u_sp_rad[i]) {
            vec3 L = dvec / max(dist, 0.0001);
            float theta = dot(L, normalize(-u_sp_dir[i]));
            float eps = max(0.001, u_sp_cos_in[i] - u_sp_cos_out[i]);
            float spot = clamp((theta - u_sp_cos_out[i]) / eps, 0.0, 1.0);
            float att = clamp(1.0 - dist / u_sp_rad[i], 0.0, 1.0);
            lit += base * u_sp_col[i] * max(dot(N, L), 0.0) * att * att * spot * u_sp_int[i];
        }
    }

    lit += v_color * u_emissive;

    if (u_style_mode == 1) {
        float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0);
        lit = mix(lit, vec3(0.08, 0.08, 0.12), step(0.65, rim));
    } else if (u_style_mode == 2) {
        float scan = 0.78 + 0.22 * sin(v_world_pos.y * 45.0 - u_time * 6.0);
        float rim = pow(1.0 - max(dot(N, V), 0.0), 2.2);
        lit = lit * scan + vec3(0.0, 0.94, 1.0) * rim * 0.55;
    } else if (u_style_mode == 3) {
        float rim = pow(1.0 - max(dot(N, V), 0.0), 2.0);
        lit = lit * 0.35 + vec3(0.22, 0.74, 0.97) * (0.35 + rim * 0.65);
    }

    f_color = vec4(lit, 1.0);
}
"""


def greedy_mesh_voxels(
    occupied_cells: Dict[Tuple[int, int, int], np.ndarray] | set,
    voxel_size: float,
    origin: np.ndarray,
) -> Dict[str, Any]:
    """
    2D slice Greedy Meshing over an integer voxel lattice.
    Merges coplanar exposed faces into larger quads, dramatically reducing triangle
    counts for static chunks and single-file HTML5 export.
    """
    if isinstance(occupied_cells, set):
        cells = {k: np.array([0.8, 0.8, 0.8], dtype=np.float32) for k in occupied_cells}
    else:
        cells = occupied_cells
    if not cells:
        return {
            "positions": np.zeros((0, 3), dtype=np.float32),
            "normals": np.zeros((0, 3), dtype=np.float32),
            "colors": np.zeros((0, 3), dtype=np.float32),
            "indices": np.zeros((0,), dtype=np.uint32),
            "quad_count": 0,
        }

    coords = np.array(list(cells.keys()), dtype=np.int32)
    bmin = coords.min(axis=0)
    bmax = coords.max(axis=0)
    occ_set = set(cells.keys())

    positions: List[List[float]] = []
    normals: List[List[float]] = []
    colors: List[List[float]] = []
    indices: List[int] = []
    quad_count = 0

    def _quant_col(c: np.ndarray) -> Tuple[int, int, int]:
        return (int(round(float(c[0]) * 31)), int(round(float(c[1]) * 31)), int(round(float(c[2]) * 31)))

    # Sweep 6 face directions: (axis, sign)
    for axis in range(3):
        u_ax = (axis + 1) % 3
        v_ax = (axis + 2) % 3
        for sign in (1, -1):
            norm = [0.0, 0.0, 0.0]
            norm[axis] = float(sign)
            for slice_d in range(int(bmin[axis]), int(bmax[axis]) + 1):
                # Build mask of exposed faces on this slice
                mask: Dict[Tuple[int, int], Tuple[Tuple[int, int, int], np.ndarray]] = {}
                for u in range(int(bmin[u_ax]), int(bmax[u_ax]) + 1):
                    for v in range(int(bmin[v_ax]), int(bmax[v_ax]) + 1):
                        key = [0, 0, 0]
                        key[axis] = slice_d
                        key[u_ax] = u
                        key[v_ax] = v
                        kt = (key[0], key[1], key[2])
                        if kt not in occ_set:
                            continue
                        nkey = list(kt)
                        nkey[axis] += sign
                        if (nkey[0], nkey[1], nkey[2]) in occ_set:
                            continue
                        col = cells[kt]
                        mask[(u, v)] = (_quant_col(col), col)

                if not mask:
                    continue

                visited = set()
                u_min, u_max = int(bmin[u_ax]), int(bmax[u_ax])
                v_min, v_max = int(bmin[v_ax]), int(bmax[v_ax])
                for v in range(v_min, v_max + 1):
                    for u in range(u_min, u_max + 1):
                        if (u, v) not in mask or (u, v) in visited:
                            continue
                        qcol, raw_col = mask[(u, v)]
                        # Expand width along u
                        w = 1
                        while (u + w, v) in mask and (u + w, v) not in visited and mask[(u + w, v)][0] == qcol:
                            w += 1
                        # Expand height along v
                        h = 1
                        done = False
                        while v + h <= v_max and not done:
                            for du in range(w):
                                p = (u + du, v + h)
                                if p not in mask or p in visited or mask[p][0] != qcol:
                                    done = True
                                    break
                            if not done:
                                h += 1
                        for dv in range(h):
                            for du in range(w):
                                visited.add((u + du, v + dv))

                        # Emit quad (4 vertices, 2 triangles)
                        base_v = len(positions)
                        face_d = slice_d + (0.5 if sign > 0 else -0.5)
                        u0, u1 = u - 0.5, u + w - 0.5
                        v0, v1 = v - 0.5, v + h - 0.5
                        corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                        if sign < 0:
                            corners = [corners[0], corners[3], corners[2], corners[1]]
                        for cu, cv in corners:
                            pt = [0.0, 0.0, 0.0]
                            pt[axis] = float(origin[axis]) + face_d * voxel_size
                            pt[u_ax] = float(origin[u_ax]) + cu * voxel_size
                            pt[v_ax] = float(origin[v_ax]) + cv * voxel_size
                            positions.append(pt)
                            normals.append(norm)
                            colors.append([float(raw_col[0]), float(raw_col[1]), float(raw_col[2])])
                        indices.extend([base_v, base_v + 1, base_v + 2, base_v, base_v + 2, base_v + 3])
                        quad_count += 1

    return {
        "positions": np.array(positions, dtype=np.float32),
        "normals": np.array(normals, dtype=np.float32),
        "colors": np.array(colors, dtype=np.float32),
        "indices": np.array(indices, dtype=np.uint32),
        "quad_count": quad_count,
    }


def apply_lights_to_program(prog: Any, cam_pos: np.ndarray, lights: Optional[Dict[str, Any]]) -> None:
    """Upload directional, hemisphere, up to 16 point lights, and up to 8 spot lights."""
    if "u_cam_pos" in prog:
        prog["u_cam_pos"].value = tuple(float(x) for x in cam_pos[:3])

    ld = lights or {}
    dirs = ld.get("directional", [])
    if dirs:
        d0 = dirs[0]
        if "u_dir_dir" in prog:
            prog["u_dir_dir"].value = tuple(float(x) for x in d0.get("direction", (-0.4, -0.8, -0.4)))
        if "u_dir_col" in prog:
            prog["u_dir_col"].value = tuple(float(x) for x in d0.get("color", (1.0, 0.95, 0.88)))
        if "u_dir_int" in prog:
            prog["u_dir_int"].value = float(d0.get("intensity", 1.25))
    else:
        if "u_dir_dir" in prog:
            prog["u_dir_dir"].value = (-0.4, -0.8, -0.4)
        if "u_dir_col" in prog:
            prog["u_dir_col"].value = (1.0, 0.95, 0.88)
        if "u_dir_int" in prog:
            prog["u_dir_int"].value = 1.1

    hemis = ld.get("hemisphere", [])
    if hemis:
        h0 = hemis[0]
        if "u_hemi_sky" in prog:
            prog["u_hemi_sky"].value = tuple(float(x) for x in h0.get("color", (0.45, 0.55, 0.75)))
        if "u_hemi_gnd" in prog:
            prog["u_hemi_gnd"].value = tuple(float(x) for x in h0.get("ground_color", (0.08, 0.10, 0.16)))
        if "u_hemi_int" in prog:
            prog["u_hemi_int"].value = float(h0.get("intensity", 0.55))
    else:
        if "u_hemi_sky" in prog:
            prog["u_hemi_sky"].value = (0.45, 0.55, 0.75)
        if "u_hemi_gnd" in prog:
            prog["u_hemi_gnd"].value = (0.08, 0.10, 0.16)
        if "u_hemi_int" in prog:
            prog["u_hemi_int"].value = 0.5

    pts = ld.get("point", [])[:16]
    if "u_point_count" in prog:
        prog["u_point_count"].value = len(pts)
        if pts:
            pos_arr = [(0.0, 0.0, 0.0)] * 16
            col_arr = [(0.0, 0.0, 0.0)] * 16
            int_arr = [0.0] * 16
            rad_arr = [1.0] * 16
            for i, p in enumerate(pts):
                pos_arr[i] = tuple(float(x) for x in p.get("position", (0.0, 1.0, 0.0)))
                col_arr[i] = tuple(float(x) for x in p.get("color", (1.0, 0.7, 0.3)))
                int_arr[i] = float(p.get("intensity", 2.0))
                rad_arr[i] = max(0.2, float(p.get("radius", 6.0)))
            prog["u_pt_pos"].value = pos_arr
            prog["u_pt_col"].value = col_arr
            prog["u_pt_int"].value = int_arr
            prog["u_pt_rad"].value = rad_arr

    spots = ld.get("spot", [])[:8]
    if "u_spot_count" in prog:
        prog["u_spot_count"].value = len(spots)
        if spots:
            import math
            s_pos = [(0.0, 0.0, 0.0)] * 8
            s_dir = [(0.0, -1.0, 0.0)] * 8
            s_col = [(1.0, 1.0, 1.0)] * 8
            s_int = [0.0] * 8
            s_rad = [1.0] * 8
            s_in = [0.95] * 8
            s_out = [0.85] * 8
            for i, sp in enumerate(spots):
                s_pos[i] = tuple(float(x) for x in sp.get("position", (0.0, 3.0, 0.0)))
                s_dir[i] = tuple(float(x) for x in sp.get("direction", (0.0, -1.0, 0.0)))
                s_col[i] = tuple(float(x) for x in sp.get("color", (1.0, 0.95, 0.8)))
                s_int[i] = float(sp.get("intensity", 2.5))
                s_rad[i] = max(0.5, float(sp.get("radius", 10.0)))
                s_in[i] = math.cos(math.radians(float(sp.get("inner_cone_deg", 18.0))))
                s_out[i] = math.cos(math.radians(float(sp.get("outer_cone_deg", 32.0))))
            prog["u_sp_pos"].value = s_pos
            prog["u_sp_dir"].value = s_dir
            prog["u_sp_col"].value = s_col
            prog["u_sp_int"].value = s_int
            prog["u_sp_rad"].value = s_rad
            prog["u_sp_cos_in"].value = s_in
            prog["u_sp_cos_out"].value = s_out


class VoxelRenderPass:
    """Single-DrawCall GPU Instanced HD Voxel Renderer."""

    STYLE_MAP = {
        "STYLE_PBR_SACRED": 0,
        "STYLE_TOON_CEL": 1,
        "STYLE_HOLOGRAM_NEON": 2,
        "STYLE_BLUEPRINT": 3,
    }

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=_VOXEL_VERT, fragment_shader=_VOXEL_FRAG)
        if "LightBlock" in self.prog:
            self.prog["LightBlock"].binding = 0
        self._cube_vbo = ctx.buffer(_CUBE_VERTICES.tobytes())
        self._cube_ibo = ctx.buffer(_CUBE_INDICES.tobytes())
        self._cache: Dict[str, Tuple[Any, Any, int]] = {}
        self._dynamic_vbo: Any = None
        self._dynamic_vao: Any = None
        self._dynamic_cap: int = 0

    def _get_vao(self, xyz: np.ndarray, rgb: np.ndarray, ao: Optional[np.ndarray], cache_key: Optional[str]):
        n = len(xyz)
        ao_arr = ao if (ao is not None and len(ao) == n) else np.ones((n,), dtype=np.float32)
        inst_data = np.column_stack([xyz.astype(np.float32), rgb.astype(np.float32), ao_arr.astype(np.float32)])
        inst_bytes = np.ascontiguousarray(inst_data, dtype=np.float32).tobytes()

        if cache_key and cache_key in self._cache:
            vao, vbo, cached_n = self._cache[cache_key]
            if cached_n == n:
                vbo.write(inst_bytes)
                return vao, n
            vao.release()
            vbo.release()

        if not cache_key and self._dynamic_vbo is not None and len(inst_bytes) <= self._dynamic_cap:
            self._dynamic_vbo.orphan(self._dynamic_cap)
            self._dynamic_vbo.write(inst_bytes)
            return self._dynamic_vao, n

        vbo = self.ctx.buffer(inst_bytes)
        vao = self.ctx.vertex_array(
            self.prog,
            [
                (self._cube_vbo, "3f 3f", "in_pos", "in_norm"),
                (vbo, "3f 3f 1f /i", "in_inst_pos", "in_inst_col", "in_inst_ao"),
            ],
            index_buffer=self._cube_ibo,
        )
        if cache_key:
            self._cache[cache_key] = (vao, vbo, n)
        else:
            if self._dynamic_vao is not None:
                self._dynamic_vao.release()
            if self._dynamic_vbo is not None:
                self._dynamic_vbo.release()
            self._dynamic_vao = vao
            self._dynamic_vbo = vbo
            self._dynamic_cap = len(inst_bytes)
        return vao, n

    def draw(
        self,
        xyz: np.ndarray,
        rgb: np.ndarray,
        voxel_size: float,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        cam_pos: np.ndarray,
        ao: Optional[np.ndarray] = None,
        lights: Optional[Dict[str, Any]] = None,
        material_style: str = "STYLE_PBR_SACRED",
        emissive: float = 0.0,
        cache_key: Optional[str] = None,
        t_sec: float = 0.0,
        shadow_tex: Any = None,
        light_vp: Optional[np.ndarray] = None,
    ) -> int:
        if len(xyz) == 0:
            return 0
        vao, count = self._get_vao(xyz, rgb, ao, cache_key)
        self.prog["u_model"].write(_mat4_bytes(model_mat))
        self.prog["u_view"].write(_mat4_bytes(view))
        self.prog["u_proj"].write(_mat4_bytes(proj))
        lvp = light_vp if light_vp is not None else np.eye(4, dtype=np.float32)
        self.prog["u_light_vp"].write(_mat4_bytes(lvp))
        self.prog["u_voxel_size"].value = float(voxel_size)
        self.prog["u_style_mode"].value = self.STYLE_MAP.get(material_style, 0)
        self.prog["u_emissive"].value = float(emissive)
        self.prog["u_time"].value = float(t_sec)

        if shadow_tex is not None:
            shadow_tex.use(location=0)
            self.prog["u_shadow_map"].value = 0
            self.prog["u_has_shadow"].value = 1
        else:
            self.prog["u_has_shadow"].value = 0

        apply_lights_to_program(self.prog, cam_pos, lights)
        vao.render(instances=count)
        return count

    def release(self) -> None:
        for vao, vbo, _ in self._cache.values():
            vao.release()
            vbo.release()
        self._cache.clear()
        if self._dynamic_vao is not None:
            self._dynamic_vao.release()
        if self._dynamic_vbo is not None:
            self._dynamic_vbo.release()
        self._cube_vbo.release()
        self._cube_ibo.release()
        self.prog.release()
