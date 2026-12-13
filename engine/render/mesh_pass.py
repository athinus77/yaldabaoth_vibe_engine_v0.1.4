"""Standard 3D PBR/Stylized Mesh Pass, Built-in Geometry Generators, and .obj/.gltf Loaders."""
from __future__ import annotations

import base64
import json
import math
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from .voxel_pass import apply_lights_to_program


def _mat4_bytes(m: np.ndarray) -> bytes:
    return np.ascontiguousarray(m.T, dtype=np.float32).tobytes()


def create_plane(size_x: float = 10.0, size_z: float = 10.0, subdiv: int = 1) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    hx, hz = size_x * 0.5, size_z * 0.5
    verts, norms, uvs, idx = [], [], [], []
    n = max(1, subdiv)
    for iy in range(n + 1):
        v = iy / n
        z = -hz + v * size_z
        for ix in range(n + 1):
            u = ix / n
            x = -hx + u * size_x
            verts.append([x, 0.0, z])
            norms.append([0.0, 1.0, 0.0])
            uvs.append([u, v])
    for iy in range(n):
        for ix in range(n):
            a = iy * (n + 1) + ix
            b = a + 1
            c = a + (n + 1)
            d = c + 1
            idx.extend([a, c, b, b, c, d])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(idx, dtype=np.int32),
    )


def create_cube(size: float = 1.0) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    h = size * 0.5
    faces = [
        ([ 1, 0, 0], [(h,-h,-h),(h,h,-h),(h,h,h),(h,-h,h)]),
        ([-1, 0, 0], [(-h,-h,h),(-h,h,h),(-h,h,-h),(-h,-h,-h)]),
        ([ 0, 1, 0], [(-h,h,-h),(-h,h,h),(h,h,h),(h,h,-h)]),
        ([ 0,-1, 0], [(-h,-h,h),(-h,-h,-h),(h,-h,-h),(h,-h,h)]),
        ([ 0, 0, 1], [(-h,-h,h),(h,-h,h),(h,h,h),(-h,h,h)]),
        ([ 0, 0,-1], [(h,-h,-h),(-h,-h,-h),(-h,h,-h),(h,h,-h)]),
    ]
    verts, norms, uvs, idx = [], [], [], []
    for fi, (nrm, corners) in enumerate(faces):
        base = fi * 4
        for c, uv in zip(corners, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            verts.append(c)
            norms.append(nrm)
            uvs.append(uv)
        idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(idx, dtype=np.int32),
    )


def create_sphere(radius: float = 0.5, rings: int = 16, sectors: int = 24) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    verts, norms, uvs, idx = [], [], [], []
    for r in range(rings + 1):
        v = r / rings
        phi = v * math.pi
        for s in range(sectors + 1):
            u = s / sectors
            theta = u * math.tau
            nx = math.sin(phi) * math.cos(theta)
            ny = math.cos(phi)
            nz = math.sin(phi) * math.sin(theta)
            verts.append([nx * radius, ny * radius, nz * radius])
            norms.append([nx, ny, nz])
            uvs.append([u, v])
    for r in range(rings):
        for s in range(sectors):
            a = r * (sectors + 1) + s
            b = a + 1
            c = a + (sectors + 1)
            d = c + 1
            idx.extend([a, b, c, b, d, c])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(idx, dtype=np.int32),
    )


def create_cylinder(radius: float = 0.5, height: float = 1.0, sectors: int = 20) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    verts, norms, uvs, idx = [], [], [], []
    hy = height * 0.5
    for y_idx, y in enumerate((-hy, hy)):
        for s in range(sectors + 1):
            u = s / sectors
            ang = u * math.tau
            nx, nz = math.cos(ang), math.sin(ang)
            verts.append([nx * radius, y, nz * radius])
            norms.append([nx, 0.0, nz])
            uvs.append([u, float(y_idx)])
    for s in range(sectors):
        a = s
        b = s + 1
        c = sectors + 1 + s
        d = c + 1
        idx.extend([a, c, b, b, c, d])
    return (
        np.array(verts, dtype=np.float32),
        np.array(norms, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(idx, dtype=np.int32),
    )


def create_terrain(size: float = 20.0, res: int = 24, height_scale: float = 0.6) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    verts, norms, uvs, idx = create_plane(size, size, subdiv=res)
    x = verts[:, 0]
    z = verts[:, 2]
    y = height_scale * (np.sin(x * 0.45) * np.cos(z * 0.45) + 0.35 * np.sin(x * 1.1 + z * 0.8))
    verts[:, 1] = y
    # Finite-difference normals
    dx = height_scale * (0.45 * np.cos(x * 0.45) * np.cos(z * 0.45) + 0.35 * 1.1 * np.cos(x * 1.1 + z * 0.8))
    dz = height_scale * (-0.45 * np.sin(x * 0.45) * np.sin(z * 0.45) + 0.35 * 0.8 * np.cos(x * 1.1 + z * 0.8))
    n = np.column_stack([-dx, np.ones_like(dx), -dz]).astype(np.float32)
    n /= np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True))
    return verts, n, uvs, idx


def load_obj(path: str | Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Minimal pure-Python Wavefront .obj parser supporting v/vt/vn and triangulated/quad faces."""
    pos_list: List[List[float]] = []
    uv_list: List[List[float]] = []
    norm_list: List[List[float]] = []
    out_v, out_n, out_uv, out_idx = [], [], [], []
    vert_map: Dict[Tuple[int, int, int], int] = {}

    for raw_line in Path(path).read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        tag = parts[0]
        if tag == "v" and len(parts) >= 4:
            pos_list.append([float(parts[1]), float(parts[2]), float(parts[3])])
        elif tag == "vt" and len(parts) >= 3:
            uv_list.append([float(parts[1]), float(parts[2])])
        elif tag == "vn" and len(parts) >= 4:
            norm_list.append([float(parts[1]), float(parts[2]), float(parts[3])])
        elif tag == "f" and len(parts) >= 4:
            face_verts: List[int] = []
            for tok in parts[1:]:
                segs = tok.split("/")
                vi = int(segs[0]) - 1 if segs[0] else 0
                ti = int(segs[1]) - 1 if len(segs) > 1 and segs[1] else -1
                ni = int(segs[2]) - 1 if len(segs) > 2 and segs[2] else -1
                key = (vi, ti, ni)
                if key not in vert_map:
                    vert_map[key] = len(out_v)
                    out_v.append(pos_list[vi])
                    out_uv.append(uv_list[ti] if 0 <= ti < len(uv_list) else [0.0, 0.0])
                    out_n.append(norm_list[ni] if 0 <= ni < len(norm_list) else [0.0, 1.0, 0.0])
                face_verts.append(vert_map[key])
            for k in range(1, len(face_verts) - 1):
                out_idx.extend([face_verts[0], face_verts[k], face_verts[k + 1]])

    return (
        np.array(out_v, dtype=np.float32),
        np.array(out_n, dtype=np.float32),
        np.array(out_uv, dtype=np.float32),
        np.array(out_idx, dtype=np.int32),
    )


def load_gltf(path: str | Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Minimal pure-Python glTF 2.0 (.gltf / .glb) mesh loader for first primitive."""
    p = Path(path)
    raw = p.read_bytes()
    bin_blob: Optional[bytes] = None
    if raw[:4] == b"glTF":
        _, _, _total_len = struct.unpack_from("<III", raw, 0)
        offset = 12
        gltf = {}
        while offset < len(raw):
            clen, ctype = struct.unpack_from("<II", raw, offset)
            chunk = raw[offset + 8 : offset + 8 + clen]
            if ctype == 0x4E4F534A:
                gltf = json.loads(chunk.decode("utf-8"))
            elif ctype == 0x004E4942:
                bin_blob = chunk
            offset += 8 + clen
    else:
        gltf = json.loads(raw.decode("utf-8"))

    buffers: List[bytes] = []
    for buf in gltf.get("buffers", []):
        uri = buf.get("uri", "")
        if not uri and bin_blob is not None:
            buffers.append(bin_blob)
        elif uri.startswith("data:"):
            _, b64 = uri.split(",", 1)
            buffers.append(base64.b64decode(b64))
        else:
            buffers.append((p.parent / uri).read_bytes())

    def _read_accessor(acc_idx: int) -> np.ndarray:
        acc = gltf["accessors"][acc_idx]
        bv = gltf["bufferViews"][acc["bufferView"]]
        blob = buffers[bv.get("buffer", 0)]
        start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        comp_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
        cnt_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
        dtype = comp_map[acc["componentType"]]
        ncomp = cnt_map[acc["type"]]
        arr = np.frombuffer(blob, dtype=dtype, count=acc["count"] * ncomp, offset=start)
        return arr.reshape(acc["count"], ncomp) if ncomp > 1 else arr

    prim = gltf["meshes"][0]["primitives"][0]
    attrs = prim["attributes"]
    verts = _read_accessor(attrs["POSITION"]).astype(np.float32)
    norms = _read_accessor(attrs["NORMAL"]).astype(np.float32) if "NORMAL" in attrs else np.tile([0.0, 1.0, 0.0], (len(verts), 1)).astype(np.float32)
    uvs = _read_accessor(attrs["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in attrs else np.zeros((len(verts), 2), dtype=np.float32)
    if "indices" in prim:
        indices = _read_accessor(prim["indices"]).astype(np.int32).ravel()
    else:
        indices = np.arange(len(verts), dtype=np.int32)
    return verts, norms, uvs, indices


def resolve_mesh_geometry(mesh_comp: Any) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    if mesh_comp.vertices is not None and mesh_comp.indices is not None:
        nrm = mesh_comp.normals if mesh_comp.normals is not None else np.tile([0.0, 1.0, 0.0], (len(mesh_comp.vertices), 1)).astype(np.float32)
        uv = mesh_comp.uvs if mesh_comp.uvs is not None else np.zeros((len(mesh_comp.vertices), 2), dtype=np.float32)
        return mesh_comp.vertices, nrm, uv, mesh_comp.indices

    mtype = mesh_comp.mesh_type
    if mtype == "plane":
        res = create_plane()
    elif mtype == "sphere":
        res = create_sphere()
    elif mtype == "cylinder":
        res = create_cylinder()
    elif mtype == "terrain":
        res = create_terrain()
    elif mtype == "obj" and mesh_comp.source_path:
        res = load_obj(mesh_comp.source_path)
    elif mtype in ("gltf", "glb") and mesh_comp.source_path:
        res = load_gltf(mesh_comp.source_path)
    else:
        res = create_cube()
    mesh_comp.vertices, mesh_comp.normals, mesh_comp.uvs, mesh_comp.indices = res
    return res


_MESH_VERT = """
#version 330 core
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform mat4 u_light_vp;

out vec3 v_world_pos;
out vec3 v_world_norm;
out vec2 v_uv;
out vec4 v_light_space;

void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    v_world_pos = wp.xyz;
    v_world_norm = normalize(mat3(u_model) * in_norm);
    v_uv = in_uv;
    v_light_space = u_light_vp * wp;
    gl_Position = u_proj * u_view * wp;
}
"""

_MESH_FRAG = """
#version 330 core
in vec3 v_world_pos;
in vec3 v_world_norm;
in vec2 v_uv;
in vec4 v_light_space;

uniform vec3 u_cam_pos;
uniform vec4 u_albedo;
uniform float u_metallic;
uniform float u_roughness;
uniform vec3 u_emissive;
uniform float u_emissive_int;
uniform int u_style_mode;
uniform float u_time;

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

uniform int u_has_shadow;
uniform sampler2D u_shadow_map;

out vec4 f_color;

float calc_shadow(vec4 ls_pos, vec3 N, vec3 L) {
    if (u_has_shadow == 0) return 0.0;
    vec3 proj = ls_pos.xyz / max(ls_pos.w, 0.0001);
    proj = proj * 0.5 + 0.5;
    if (proj.z > 1.0 || proj.x < 0.0 || proj.x > 1.0 || proj.y < 0.0 || proj.y > 1.0)
        return 0.0;
    float bias = max(0.004 * (1.0 - dot(N, L)), 0.001);
    float sh = 0.0;
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    for (int x = -1; x <= 1; ++x) {
        for (int y = -1; y <= 1; ++y) {
            float d = texture(u_shadow_map, proj.xy + vec2(x, y) * texel).r;
            sh += (proj.z - bias > d) ? 1.0 : 0.0;
        }
    }
    return sh / 9.0;
}

void main() {
    vec3 N = normalize(v_world_norm);
    vec3 V = normalize(u_cam_pos - v_world_pos);
    vec3 base = u_albedo.rgb;
    vec3 hemi = mix(u_hemi_gnd, u_hemi_sky, N.y * 0.5 + 0.5) * u_hemi_int;

    vec3 L_dir = normalize(-u_dir_dir);
    vec3 H = normalize(L_dir + V);
    float ndl = max(dot(N, L_dir), 0.0);
    if (u_style_mode == 1) {
        ndl = ndl > 0.65 ? 1.0 : (ndl > 0.25 ? 0.5 : 0.18);
    }
    float spec_pow = mix(96.0, 6.0, clamp(u_roughness, 0.05, 1.0));
    float spec = pow(max(dot(N, H), 0.0), spec_pow) * (0.25 + 0.65 * u_metallic);
    float sh = calc_shadow(v_light_space, N, L_dir);
    vec3 lit = base * hemi + (1.0 - sh) * (base * u_dir_col * u_dir_int * ndl + u_dir_col * spec * u_dir_int);

    for (int i = 0; i < u_point_count; ++i) {
        vec3 dvec = u_pt_pos[i] - v_world_pos;
        float dist = length(dvec);
        if (dist < u_pt_rad[i]) {
            vec3 L = dvec / max(dist, 0.0001);
            float att = clamp(1.0 - dist / u_pt_rad[i], 0.0, 1.0);
            att = att * att * u_pt_int[i];
            lit += base * u_pt_col[i] * max(dot(N, L), 0.0) * att;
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

    lit += u_emissive * u_emissive_int;

    if (u_style_mode == 2) {
        float scan = 0.78 + 0.22 * sin(v_world_pos.y * 35.0 - u_time * 5.0);
        float rim = pow(1.0 - max(dot(N, V), 0.0), 2.2);
        lit = lit * scan + vec3(0.0, 0.94, 1.0) * rim * 0.55;
    } else if (u_style_mode == 3) {
        float grid = step(0.92, fract(v_world_pos.x * 2.0)) + step(0.92, fract(v_world_pos.z * 2.0));
        lit = mix(lit * 0.35 + vec3(0.05, 0.16, 0.30), vec3(0.22, 0.74, 0.97), clamp(grid, 0.0, 1.0));
    }

    f_color = vec4(lit + vec3(v_uv.x * 1e-5, v_uv.y * 1e-5, 0.0), u_albedo.a);
}
"""


class MeshRenderPass:
    """Standard PBR & Stylized 3D Mesh Render Pass."""

    STYLE_MAP = {
        "STYLE_PBR_SACRED": 0,
        "STYLE_TOON_CEL": 1,
        "STYLE_HOLOGRAM_NEON": 2,
        "STYLE_BLUEPRINT": 3,
    }

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=_MESH_VERT, fragment_shader=_MESH_FRAG)
        if "LightBlock" in self.prog:
            self.prog["LightBlock"].binding = 0
        self._cache: Dict[str, Tuple[Any, Any, Any]] = {}
        self._dyn_vao: Any = None
        self._dyn_vbo: Any = None
        self._dyn_ibo: Any = None

    def _get_vao(self, vertices: np.ndarray, normals: np.ndarray, uvs: np.ndarray, indices: np.ndarray, cache_key: Optional[str]):
        if cache_key and cache_key in self._cache:
            return self._cache[cache_key][0]
        vdata = np.column_stack([
            vertices.astype(np.float32),
            normals.astype(np.float32),
            uvs.astype(np.float32),
        ])
        vbo = self.ctx.buffer(np.ascontiguousarray(vdata, dtype=np.float32).tobytes())
        ibo = self.ctx.buffer(np.ascontiguousarray(indices, dtype=np.int32).tobytes())
        vao = self.ctx.vertex_array(self.prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")], index_buffer=ibo, skip_errors=True)
        if cache_key:
            self._cache[cache_key] = (vao, vbo, ibo)
        else:
            for obj in (self._dyn_vao, self._dyn_vbo, self._dyn_ibo):
                if obj is not None:
                    obj.release()
            self._dyn_vao, self._dyn_vbo, self._dyn_ibo = vao, vbo, ibo
        return vao

    def draw(
        self,
        vertices: np.ndarray,
        normals: np.ndarray,
        uvs: np.ndarray,
        indices: np.ndarray,
        model_mat: np.ndarray,
        view: np.ndarray,
        proj: np.ndarray,
        cam_pos: np.ndarray,
        material: Optional[Dict[str, Any]] = None,
        lights: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        t_sec: float = 0.0,
        shadow_tex: Any = None,
        light_vp: Optional[np.ndarray] = None,
    ) -> None:
        if len(vertices) == 0 or len(indices) == 0:
            return
        vao = self._get_vao(vertices, normals, uvs, indices, cache_key)
        mat = material or {}
        albedo = mat.get("albedo", (0.8, 0.8, 0.82, 1.0))
        emissive = mat.get("emissive", (0.0, 0.0, 0.0))

        self.prog["u_model"].write(_mat4_bytes(model_mat))
        self.prog["u_view"].write(_mat4_bytes(view))
        self.prog["u_proj"].write(_mat4_bytes(proj))
        lvp = light_vp if light_vp is not None else np.eye(4, dtype=np.float32)
        self.prog["u_light_vp"].write(_mat4_bytes(lvp))
        self.prog["u_albedo"].value = tuple(float(x) for x in albedo)
        self.prog["u_metallic"].value = float(mat.get("metallic", 0.0))
        self.prog["u_roughness"].value = float(mat.get("roughness", 0.6))
        self.prog["u_emissive"].value = tuple(float(x) for x in emissive)
        self.prog["u_emissive_int"].value = float(mat.get("emissive_intensity", 0.0))
        self.prog["u_style_mode"].value = self.STYLE_MAP.get(mat.get("material_style", "STYLE_PBR_SACRED"), 0)
        self.prog["u_time"].value = float(t_sec)

        if shadow_tex is not None:
            shadow_tex.use(location=0)
            self.prog["u_shadow_map"].value = 0
            self.prog["u_has_shadow"].value = 1
        else:
            self.prog["u_has_shadow"].value = 0

        apply_lights_to_program(self.prog, cam_pos, lights)
        vao.render()

    def release(self) -> None:
        for vao, vbo, ibo in self._cache.values():
            vao.release()
            vbo.release()
            ibo.release()
        self._cache.clear()
        for obj in (self._dyn_vao, self._dyn_vbo, self._dyn_ibo):
            if obj is not None:
                obj.release()
        self.prog.release()
