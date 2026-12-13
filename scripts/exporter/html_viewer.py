#!/usr/bin/env python3
"""
100% Offline Self-Contained Interactive 3D HTML5/WebGL Inspector Exporter.
Supports:
  - kind="pointcloud": Soft-edge radial-Gaussian feathered glowing orbs (GLSL shader
    with additive glow, luminous hot core, interactive feather/glow/size sliders)
  - kind="voxel": Shaded 3D voxel cube sculptures with automatic internal face culling,
    directional + hemisphere lighting, subtle cube-edge shading, and depth testing.
  - Zero external CDN dependencies (runs offline in any browser & inside Canvas).
  - Built-in one-click Blender-ready .OBJ + .MTL download directly from the viewer.
"""
import base64
import json
from pathlib import Path
import numpy as np


def _infer_voxel_step(xyz: np.ndarray, default_step: float = 0.048) -> float:
    if len(xyz) < 2:
        return default_step
    diffs = []
    for axis in range(3):
        u = np.unique(np.round(xyz[:, axis], 5))
        if len(u) > 1:
            d = np.diff(u)
            d = d[d > 1e-4]
            if len(d) > 0:
                diffs.append(float(np.min(d)))
    return float(min(diffs)) if diffs else default_step


def _pack_model_b64(data: dict, kind: str, max_points: int = 20000, seed: int = 42):
    xyz = np.asarray(data["xyz"], dtype=np.float32)
    rgb = np.clip(np.asarray(data["rgb"], dtype=np.float32), 0.0, 1.0)
    sz = np.asarray(data.get("size", np.ones(len(xyz), dtype=np.float32)), dtype=np.float32)

    if kind == "pointcloud" and len(xyz) > max_points:
        rng = np.random.default_rng(seed)
        sel = rng.choice(len(xyz), size=max_points, replace=False)
        sel.sort()
        xyz, rgb, sz = xyz[sel], rgb[sel], sz[sel]

    # Center & normalize bounding radius for ideal camera framing
    center = (xyz.min(axis=0) + xyz.max(axis=0)) * 0.5
    xyz_c = (xyz - center).astype(np.float32)
    step = float(data.get("voxel_step") or _infer_voxel_step(xyz)) if kind == "voxel" else 0.0

    xyz_b64 = base64.b64encode(xyz_c.tobytes()).decode("ascii")
    rgb_u8 = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    rgb_b64 = base64.b64encode(rgb_u8.tobytes()).decode("ascii")
    sz_b64 = base64.b64encode(sz.astype(np.float32).tobytes()).decode("ascii")

    return {
        "kind": kind,
        "count": int(len(xyz_c)),
        "voxelStep": round(step, 6),
        "xyzB64": xyz_b64,
        "rgbB64": rgb_b64,
        "szB64": sz_b64,
    }


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__ — 3D 交互检视器</title>
<style>
  :root {
    --bg: #070912;
    --panel: rgba(13, 18, 34, 0.84);
    --border: rgba(245, 180, 65, 0.28);
    --gold: #f5b441;
    --text: #eef2ff;
    --muted: #94a3b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    user-select: none;
  }
  #glCanvas {
    position: fixed; inset: 0; width: 100%; height: 100%;
    display: block; cursor: grab;
  }
  #glCanvas:active { cursor: grabbing; }

  .hud-top {
    position: fixed; top: 16px; left: 16px; z-index: 10;
    background: var(--panel); backdrop-filter: blur(12px);
    border: 1px solid var(--border); border-radius: 14px;
    padding: 12px 16px; max-width: 340px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.45);
  }
  .badge {
    display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
    padding: 2px 8px; border-radius: 999px;
    background: rgba(245, 180, 65, 0.16); color: var(--gold);
    border: 1px solid rgba(245, 180, 65, 0.35); margin-bottom: 6px;
  }
  .title { font-size: 16px; font-weight: 700; color: #fff; line-height: 1.3; }
  .subtitle { font-size: 12px; color: var(--muted); margin-top: 4px; line-height: 1.45; }
  .stats {
    display: flex; gap: 12px; margin-top: 8px; padding-top: 8px;
    border-top: 1px solid rgba(255,255,255,0.08); font-size: 11px; color: #cbd5e1;
  }
  .stats span b { color: var(--gold); font-weight: 600; }

  .panel {
    position: fixed; top: 16px; right: 16px; z-index: 10; width: 258px;
    background: var(--panel); backdrop-filter: blur(12px);
    border: 1px solid var(--border); border-radius: 14px;
    padding: 14px; box-shadow: 0 12px 32px rgba(0,0,0,0.45);
    max-height: calc(100vh - 32px); overflow-y: auto;
  }
  .panel h3 {
    font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em;
    color: var(--gold); margin-bottom: 10px; display: flex; justify-content: space-between;
  }
  .ctrl { margin-bottom: 11px; }
  .ctrl label {
    display: flex; justify-content: space-between; font-size: 12px; color: #dbeafe; margin-bottom: 4px;
  }
  .ctrl label span { color: var(--gold); font-variant-numeric: tabular-nums; }
  input[type="range"] {
    width: 100%; accent-color: var(--gold); cursor: pointer; height: 5px;
  }
  .btn-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 8px; }
  button {
    background: rgba(255,255,255,0.06); color: #f8fafc;
    border: 1px solid rgba(255,255,255,0.14); border-radius: 9px;
    padding: 7px 10px; font-size: 12px; cursor: pointer; transition: all 0.16s ease;
  }
  button:hover { background: rgba(245, 180, 65, 0.2); border-color: var(--gold); }
  button.active { background: rgba(245, 180, 65, 0.24); border-color: var(--gold); color: #fef3c7; }
  button.primary {
    grid-column: span 2; background: linear-gradient(135deg, #d97706, #f59e0b);
    color: #0b0f19; font-weight: 700; border: none; padding: 9px 12px; margin-top: 4px;
  }
  button.primary:hover { filter: brightness(1.1); }

  .hint {
    position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%); z-index: 10;
    background: rgba(10, 14, 26, 0.78); border: 1px solid rgba(255,255,255,0.1);
    border-radius: 999px; padding: 6px 16px; font-size: 12px; color: #cbd5e1;
    pointer-events: none; white-space: nowrap;
  }
  @media (max-width: 680px) {
    .panel { top: auto; bottom: 48px; right: 12px; width: 220px; padding: 10px; }
    .hud-top { max-width: 240px; padding: 10px 12px; }
    .hint { font-size: 11px; padding: 5px 12px; }
  }
</style>
</head>
<body>
<canvas id="glCanvas"></canvas>

<div class="hud-top">
  <div class="badge" id="modeBadge">__MODE_LABEL__</div>
  <div class="title">__TITLE__</div>
  <div class="subtitle">__SUBTITLE__</div>
  <div class="stats">
    <span>元素: <b id="statCount">0</b></span>
    <span>FPS: <b id="statFps">60</b></span>
    <span>渲染: <b id="statEngine">WebGL</b></span>
  </div>
</div>

<div class="panel">
  <h3>检视与光效控制</h3>
  <div class="ctrl">
    <label>实时 3D 动效 <span id="valMotion">羽翼/悬浮</span></label>
    <select id="selMotion" style="width:100%;background:rgba(15,23,42,0.92);color:#f8fafc;border:1px solid rgba(245,180,65,0.35);border-radius:8px;padding:6px 8px;font-size:12px;cursor:pointer;">
      <option value="1">悬浮公转呼吸 (Levitate)</option>
      <option value="2">火焰升腾曳动 (Flame Rise)</option>
      <option value="3" selected>羽翼律动振翅 (Wing Flap)</option>
      <option value="4">星云螺旋涡旋 (Vortex Spin)</option>
      <option value="5">空间引力涟漪 (Harmonic Wave)</option>
      <option value="6">流光丝带飘动 (Ribbon Flow)</option>
      <option value="7">暗影震颤裂变 (Seismic Tremor)</option>
      <option value="0">暂停动效 (Static)</option>
    </select>
  </div>
  <div id="pcControls" style="display:none;">
    <div class="ctrl">
      <label>光点尺寸 <span id="valPtSize">4.00</span></label>
      <input id="slPtSize" type="range" min="3.0" max="28.0" step="0.5" value="4.0" />
    </div>
    <div class="ctrl">
      <label>边缘虚化度 (Feather) <span id="valFeather">2.00</span></label>
      <input id="slFeather" type="range" min="0.5" max="4.0" step="0.05" value="2.0" />
    </div>
    <div class="ctrl">
      <label>发光强度 (Glow) <span id="valGlow">0.40</span></label>
      <input id="slGlow" type="range" min="0.4" max="2.4" step="0.05" value="0.4" />
    </div>
  </div>
  <div id="voxControls" style="display:none;">
    <div class="ctrl">
      <label>体素块缩放 <span id="valVoxScale">0.98</span></label>
      <input id="slVoxScale" type="range" min="0.72" max="1.00" step="0.01" value="0.98" />
    </div>
    <div class="ctrl">
      <label>立体光照 <span id="valLight">1.10</span></label>
      <input id="slLight" type="range" min="0.6" max="1.7" step="0.05" value="1.10" />
    </div>
    <div class="ctrl">
      <label>边缘轮廓对比 <span id="valBevel">0.28</span></label>
      <input id="slBevel" type="range" min="0.0" max="0.65" step="0.02" value="0.28" />
    </div>
  </div>
  <div class="btn-row">
    <button id="btnAutoRot" class="active">自动旋转: 开</button>
    <button id="btnGrid" class="active">3D 网格: 开</button>
    <button id="btnTheme">切换背景</button>
    <button id="btnReset">重置视角</button>
    <button id="btnExportObj" class="primary">导出 Blender .OBJ 模型</button>
  </div>
</div>

<div class="hint">左键拖拽旋转 · 滚轮缩放 · 右键/Shift拖拽平移 · 双击重置视角</div>

<script>
const MODEL_DATA = __MODEL_JSON__;

function b64ToF32(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}
function b64ToU8(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

const xyzArr = b64ToF32(MODEL_DATA.xyzB64);
const rgbU8  = b64ToU8(MODEL_DATA.rgbB64);
const szArr  = b64ToF32(MODEL_DATA.szB64);
const N = MODEL_DATA.count;
const IS_VOXEL = MODEL_DATA.kind === "voxel";
document.getElementById("statCount").textContent = N.toLocaleString();
document.getElementById(IS_VOXEL ? "voxControls" : "pcControls").style.display = "block";

// Camera & UI State
const state = {
  yaw: -0.45,
  pitch: 0.24,
  dist: IS_VOXEL ? 3.15 : 3.05,
  panX: 0,
  panY: 0,
  autoRotate: true,
  motionMode: 3,
  motionTime: 0,
  showGrid: true,
  themeIdx: 0,
  // Point cloud glow params
  ptSize: 4.0,
  feather: 2.0,
  glow: 0.4,
  // Voxel params
  voxScale: 0.98,
  light: 1.10,
  bevel: 0.28,
};

const THEMES = [
  { name: "深空暗金", bg: [0.028, 0.035, 0.072, 1.0], css: "#070912" },
  { name: "玄曜纯黑", bg: [0.008, 0.008, 0.014, 1.0], css: "#020204" },
  { name: "青蓝展厅", bg: [0.055, 0.095, 0.145, 1.0], css: "#0e1825" },
];

// Minimal 4x4 Matrix Math
function mat4Perspective(fovy, aspect, near, far) {
  const f = 1.0 / Math.tan(fovy / 2), nf = 1 / (near - far);
  return new Float32Array([
    f / aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far + near) * nf, -1,
    0, 0, (2 * far * near) * nf, 0,
  ]);
}
function mat4Mul(a, b) {
  const out = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      out[c * 4 + r] =
        a[0 * 4 + r] * b[c * 4 + 0] +
        a[1 * 4 + r] * b[c * 4 + 1] +
        a[2 * 4 + r] * b[c * 4 + 2] +
        a[3 * 4 + r] * b[c * 4 + 3];
    }
  }
  return out;
}
function buildViewMatrix() {
  const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
  const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
  const rotY = new Float32Array([cy, 0, -sy, 0, 0, 1, 0, 0, sy, 0, cy, 0, 0, 0, 0, 1]);
  const rotX = new Float32Array([1, 0, 0, 0, 0, cp, sp, 0, 0, -sp, cp, 0, 0, 0, 0, 1]);
  const trans = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, state.panX, state.panY, -state.dist, 1]);
  return mat4Mul(trans, mat4Mul(rotX, rotY));
}

// Build culled voxel mesh buffers (positions, normals, colors, localUV for subtle edge bevel)
function buildVoxelMesh(scaleFactor) {
  const step = MODEL_DATA.voxelStep || 0.048;
  const occ = new Set();
  const qx = new Int32Array(N), qy = new Int32Array(N), qz = new Int32Array(N);
  for (let i = 0; i < N; i++) {
    const gx = Math.round(xyzArr[i * 3] / step);
    const gy = Math.round(xyzArr[i * 3 + 1] / step);
    const gz = Math.round(xyzArr[i * 3 + 2] / step);
    qx[i] = gx; qy[i] = gy; qz[i] = gz;
    occ.add(`${gx},${gy},${gz}`);
  }
  const FACES = [
    { d:[1,0,0],  n:[1,0,0],  c:[[.5,-.5,-.5],[.5,.5,-.5],[.5,.5,.5],[.5,-.5,.5]] },
    { d:[-1,0,0], n:[-1,0,0], c:[[-.5,-.5,.5],[-.5,.5,.5],[-.5,.5,-.5],[-.5,-.5,-.5]] },
    { d:[0,1,0],  n:[0,1,0],  c:[[-.5,.5,-.5],[-.5,.5,.5],[.5,.5,.5],[.5,.5,-.5]] },
    { d:[0,-1,0], n:[0,-1,0], c:[[-.5,-.5,.5],[-.5,-.5,-.5],[.5,-.5,-.5],[.5,-.5,.5]] },
    { d:[0,0,1],  n:[0,0,1],  c:[[-.5,-.5,.5],[.5,-.5,.5],[.5,.5,.5],[-.5,.5,.5]] },
    { d:[0,0,-1], n:[0,0,-1], c:[[.5,-.5,-.5],[-.5,-.5,-.5],[-.5,.5,-.5],[.5,.5,-.5]] },
  ];
  const UVS = [[0,0],[1,0],[1,1],[0,1]];
  const TRI = [0, 1, 2, 0, 2, 3];
  const pos = [], norm = [], col = [], uv = [];
  const s = step * scaleFactor;
  const cull = scaleFactor >= 0.96;

  for (let i = 0; i < N; i++) {
    const cx = xyzArr[i * 3], cy = xyzArr[i * 3 + 1], cz = xyzArr[i * 3 + 2];
    const r = rgbU8[i * 3] / 255, g = rgbU8[i * 3 + 1] / 255, b = rgbU8[i * 3 + 2] / 255;
    const gx = qx[i], gy = qy[i], gz = qz[i];
    for (let f = 0; f < 6; f++) {
      const face = FACES[f];
      if (cull && occ.has(`${gx + face.d[0]},${gy + face.d[1]},${gz + face.d[2]}`)) continue;
      for (let t = 0; t < 6; t++) {
        const k = TRI[t];
        const corner = face.c[k];
        pos.push(cx + corner[0] * s, cy + corner[1] * s, cz + corner[2] * s);
        norm.push(face.n[0], face.n[1], face.n[2]);
        col.push(r, g, b);
        uv.push(UVS[k][0], UVS[k][1]);
      }
    }
  }
  return {
    pos: new Float32Array(pos),
    norm: new Float32Array(norm),
    col: new Float32Array(col),
    uv: new Float32Array(uv),
    vertCount: pos.length / 3,
  };
}

// Build 3D floor reference grid vertices
function buildGridLines(yFloor = -0.82) {
  const verts = [];
  for (let k = -6; k <= 6; k++) {
    const v = k * 0.28;
    verts.push(v, yFloor, -1.68, v, yFloor, 1.68);
    verts.push(-1.68, yFloor, v, 1.68, yFloor, v);
  }
  return new Float32Array(verts);
}

const canvas = document.getElementById("glCanvas");
const gl = canvas.getContext("webgl", { antialias: true, alpha: false, preserveDrawingBuffer: false });

function compileShader(type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    console.error(gl.getShaderInfoLog(sh));
  }
  return sh;
}
function createProgram(vs, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compileShader(gl.VERTEX_SHADER, vs));
  gl.attachShader(p, compileShader(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  return p;
}

let renderFrame;

if (gl) {
  // Grid shader
  const gridProg = createProgram(
    `attribute vec3 aPos; uniform mat4 uMVP; void main(){ gl_Position = uMVP * vec4(aPos, 1.0); }`,
    `precision mediump float; uniform vec4 uColor; void main(){ gl_FragColor = uColor; }`
  );
  const gridVerts = buildGridLines(-0.82);
  const gridBuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
  gl.bufferData(gl.ARRAY_BUFFER, gridVerts, gl.STATIC_DRAW);

  if (!IS_VOXEL) {
    // Soft-Edge Feathered Glowing Point-Cloud Shader ("边缘虚化 + 发光效果")
    const pcProg = createProgram(
      `attribute vec3 aPos;
       attribute vec3 aCol;
       attribute float aSz;
       uniform mat4 uMVP;
       uniform float uPtScale;
       uniform float uDpr;
       uniform float uTime;
       uniform int uMotion;
       varying vec3 vCol;
       varying float vDepthFade;
       vec3 applyMotion3D(vec3 p, float t, int m) {
         float r = length(p.xz);
         if (m == 1) {
           p.y += sin(t * 1.6) * 0.065;
           p.x += sin(t * 0.95) * 0.04;
           p *= 1.0 + 0.025 * sin(t * 2.2);
         } else if (m == 2) {
           float hw = pow(clamp((p.y + 0.55) / 1.25, 0.0, 1.0), 1.3);
           p.x += sin(p.y * 5.2 - t * 3.8 + p.z * 2.1) * 0.075 * hw;
           p.z += cos(p.y * 4.8 - t * 3.5 + p.x * 2.1) * 0.075 * hw;
           p.y += sin(t * 2.8 + r * 4.0) * 0.045 * hw;
         } else if (m == 3) {
           float ax = abs(p.x);
           float ww = pow(clamp((ax - 0.16) / 0.85, 0.0, 1.0), 1.25);
           p.y += sin(t * 2.5 - ax * 2.2) * 0.18 * ww + sin(t * 1.4) * 0.04;
           p.z += cos(t * 2.5 - ax * 2.2) * 0.065 * ww;
         } else if (m == 4) {
           float ang = (t * 0.45) / (0.45 + r);
           float ca = cos(ang), sa = sin(ang);
           p.xz = mat2(ca, -sa, sa, ca) * p.xz;
           p.y += sin(r * 4.5 - t * 2.2) * 0.04;
         } else if (m == 5) {
           float w = sin(r * 6.5 - t * 3.2);
           p.y += w * 0.075;
           p.xz *= 1.0 + w * 0.035;
         } else if (m == 6) {
           float w1 = sin(p.x * 3.8 - t * 2.6);
           p.y += w1 * 0.075 + cos(p.z * 3.4 - t * 2.1) * 0.04;
           p.z += w1 * 0.055;
         } else if (m == 7) {
           p.x += sin(t * 4.2 + p.y * 6.0) * 0.055 + sin(t * 14.0 + p.y * 19.0) * 0.022;
           p.z += cos(t * 12.5 + p.z * 17.0) * 0.022;
         }
         return p;
       }
       void main() {
         vec3 animPos = applyMotion3D(aPos, uTime, uMotion);
         vec4 clip = uMVP * vec4(animPos, 1.0);
         gl_Position = clip;
         float dist = max(0.6, clip.w);
         gl_PointSize = clamp((uPtScale * aSz * uDpr * 2.2) / dist, 2.0, 64.0);
         vCol = aCol;
         vDepthFade = clamp(1.32 - dist * 0.14, 0.35, 1.15);
       }`,
      `precision mediump float;
       varying vec3 vCol;
       varying float vDepthFade;
       uniform float uFeather;
       uniform float uGlow;
       void main() {
         vec2 p = gl_PointCoord - vec2(0.5);
         float d = length(p) * 2.0;
         if (d > 1.0) discard;
         // Smooth Gaussian radial feathering: bright hot core fading silkily to 0 at edge
         float radial = pow(max(0.0, 1.0 - d), uFeather);
         float halo = exp(-d * d * (1.8 + uFeather * 0.7));
         float alpha = clamp(radial * 0.55 + halo * 0.55, 0.0, 1.0) * vDepthFade;
         float core = exp(-d * d * 9.5) * 0.58;
         vec3 col = mix(vCol, vec3(1.0, 0.98, 0.92), core) * uGlow;
         gl_FragColor = vec4(col * alpha, alpha);
       }`
    );
    const posBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
    gl.bufferData(gl.ARRAY_BUFFER, xyzArr, gl.STATIC_DRAW);

    const colF32 = new Float32Array(rgbU8.length);
    for (let i = 0; i < rgbU8.length; i++) colF32[i] = rgbU8[i] / 255.0;
    const colBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
    gl.bufferData(gl.ARRAY_BUFFER, colF32, gl.STATIC_DRAW);

    const szBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, szBuf);
    gl.bufferData(gl.ARRAY_BUFFER, szArr, gl.STATIC_DRAW);

    renderFrame = function(mvp, dpr) {
      if (state.showGrid) {
        gl.useProgram(gridProg);
        gl.disable(gl.DEPTH_TEST);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.uniformMatrix4fv(gl.getUniformLocation(gridProg, "uMVP"), false, mvp);
        gl.uniform4f(gl.getUniformLocation(gridProg, "uColor"), 0.25, 0.52, 0.78, 0.24);
        const loc = gl.getAttribLocation(gridProg, "aPos");
        gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.LINES, 0, gridVerts.length / 3);
      }

      gl.useProgram(pcProg);
      gl.disable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      // Additive glowing blend for luminous feathered energy particles
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.uniformMatrix4fv(gl.getUniformLocation(pcProg, "uMVP"), false, mvp);
      gl.uniform1f(gl.getUniformLocation(pcProg, "uPtScale"), state.ptSize);
      gl.uniform1f(gl.getUniformLocation(pcProg, "uDpr"), dpr);
      gl.uniform1f(gl.getUniformLocation(pcProg, "uFeather"), state.feather);
      gl.uniform1f(gl.getUniformLocation(pcProg, "uGlow"), state.glow * 0.62);
      gl.uniform1f(gl.getUniformLocation(pcProg, "uTime"), state.motionTime);
      gl.uniform1i(gl.getUniformLocation(pcProg, "uMotion"), state.motionMode);

      const lPos = gl.getAttribLocation(pcProg, "aPos");
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.enableVertexAttribArray(lPos);
      gl.vertexAttribPointer(lPos, 3, gl.FLOAT, false, 0, 0);

      const lCol = gl.getAttribLocation(pcProg, "aCol");
      gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
      gl.enableVertexAttribArray(lCol);
      gl.vertexAttribPointer(lCol, 3, gl.FLOAT, false, 0, 0);

      const lSz = gl.getAttribLocation(pcProg, "aSz");
      gl.bindBuffer(gl.ARRAY_BUFFER, szBuf);
      gl.enableVertexAttribArray(lSz);
      gl.vertexAttribPointer(lSz, 1, gl.FLOAT, false, 0, 0);

      gl.drawArrays(gl.POINTS, 0, N);
    };
  } else {
    // Shaded 3D Voxel Mesh Shader
    const voxProg = createProgram(
      `attribute vec3 aPos;
       attribute vec3 aNorm;
       attribute vec3 aCol;
       attribute vec2 aUV;
       uniform mat4 uMVP;
       uniform float uTime;
       uniform int uMotion;
       varying vec3 vNorm;
       varying vec3 vCol;
       varying vec2 vUV;
       vec3 applyMotionV(vec3 p, float t, int m) {
         float r = length(p.xz);
         if (m == 1) { p.y += sin(t * 1.6) * 0.06; p *= 1.0 + 0.02 * sin(t * 2.2); }
         else if (m == 2) { float hw = clamp((p.y + 0.5)/1.2, 0.0, 1.0); p.x += sin(p.y*5.0 - t*3.5)*0.06*hw; p.z += cos(p.y*4.5 - t*3.2)*0.06*hw; }
         else if (m == 3) { float ax = abs(p.x); float ww = clamp((ax - 0.16)/0.85, 0.0, 1.0); p.y += sin(t*2.5 - ax*2.2)*0.16*ww + sin(t*1.4)*0.04; }
         else if (m == 4) { float ang = (t*0.4)/(0.45+r); float ca=cos(ang), sa=sin(ang); p.xz = mat2(ca,-sa,sa,ca)*p.xz; }
         else if (m == 5) { p.y += sin(r*6.5 - t*3.2)*0.07; }
         else if (m == 6) { p.y += sin(p.x*3.8 - t*2.6)*0.07; p.z += sin(p.x*3.8 - t*2.6)*0.05; }
         else if (m == 7) { p.x += sin(t*4.2 + p.y*6.0)*0.05 + sin(t*14.0 + p.y*19.0)*0.018; }
         return p;
       }
       void main() {
         gl_Position = uMVP * vec4(applyMotionV(aPos, uTime, uMotion), 1.0);
         vNorm = aNorm;
         vCol = aCol;
         vUV = aUV;
       }`,
      `precision mediump float;
       varying vec3 vNorm;
       varying vec3 vCol;
       varying vec2 vUV;
       uniform float uLight;
       uniform float uBevel;
       void main() {
         vec3 lDir1 = normalize(vec3(0.55, 0.85, 0.65));
         vec3 lDir2 = normalize(vec3(-0.6, -0.3, -0.5));
         float diff1 = max(dot(vNorm, lDir1), 0.0);
         float diff2 = max(dot(vNorm, lDir2), 0.0) * 0.25;
         float hemi = 0.42 + 0.14 * vNorm.y;
         float shade = (hemi + diff1 * 0.62 + diff2) * uLight;
         float edge = min(min(vUV.x, 1.0 - vUV.x), min(vUV.y, 1.0 - vUV.y));
         float border = mix(1.0 - uBevel, 1.0, smoothstep(0.0, 0.09, edge));
         vec3 c = vCol * shade * border;
         gl_FragColor = vec4(c, 1.0);
       }`
    );

    let vMesh = buildVoxelMesh(state.voxScale);
    const posBuf = gl.createBuffer();
    const normBuf = gl.createBuffer();
    const colBuf = gl.createBuffer();
    const uvBuf = gl.createBuffer();

    function uploadVoxelBuffers(scaleVal) {
      vMesh = buildVoxelMesh(scaleVal);
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.bufferData(gl.ARRAY_BUFFER, vMesh.pos, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
      gl.bufferData(gl.ARRAY_BUFFER, vMesh.norm, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
      gl.bufferData(gl.ARRAY_BUFFER, vMesh.col, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf);
      gl.bufferData(gl.ARRAY_BUFFER, vMesh.uv, gl.STATIC_DRAW);
    }
    uploadVoxelBuffers(state.voxScale);
    window._rebuildVoxels = uploadVoxelBuffers;

    renderFrame = function(mvp) {
      gl.enable(gl.DEPTH_TEST);
      gl.disable(gl.BLEND);

      if (state.showGrid) {
        gl.useProgram(gridProg);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        gl.uniformMatrix4fv(gl.getUniformLocation(gridProg, "uMVP"), false, mvp);
        gl.uniform4f(gl.getUniformLocation(gridProg, "uColor"), 0.28, 0.56, 0.82, 0.26);
        const loc = gl.getAttribLocation(gridProg, "aPos");
        gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 3, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.LINES, 0, gridVerts.length / 3);
        gl.disable(gl.BLEND);
      }

      gl.useProgram(voxProg);
      gl.uniformMatrix4fv(gl.getUniformLocation(voxProg, "uMVP"), false, mvp);
      gl.uniform1f(gl.getUniformLocation(voxProg, "uLight"), state.light);
      gl.uniform1f(gl.getUniformLocation(voxProg, "uBevel"), state.bevel);
      gl.uniform1f(gl.getUniformLocation(voxProg, "uTime"), state.motionTime);
      gl.uniform1i(gl.getUniformLocation(voxProg, "uMotion"), state.motionMode);

      const lPos = gl.getAttribLocation(voxProg, "aPos");
      gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
      gl.enableVertexAttribArray(lPos);
      gl.vertexAttribPointer(lPos, 3, gl.FLOAT, false, 0, 0);

      const lNorm = gl.getAttribLocation(voxProg, "aNorm");
      gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
      gl.enableVertexAttribArray(lNorm);
      gl.vertexAttribPointer(lNorm, 3, gl.FLOAT, false, 0, 0);

      const lCol = gl.getAttribLocation(voxProg, "aCol");
      gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
      gl.enableVertexAttribArray(lCol);
      gl.vertexAttribPointer(lCol, 3, gl.FLOAT, false, 0, 0);

      const lUV = gl.getAttribLocation(voxProg, "aUV");
      gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf);
      gl.enableVertexAttribArray(lUV);
      gl.vertexAttribPointer(lUV, 2, gl.FLOAT, false, 0, 0);

      gl.drawArrays(gl.TRIANGLES, 0, vMesh.vertCount);
    };
  }
} else {
  // Software Canvas2D fallback if WebGL is unavailable
  document.getElementById("statEngine").textContent = "Canvas2D";
  const ctx2d = canvas.getContext("2d");
  renderFrame = function() {
    const w = canvas.width, h = canvas.height;
    ctx2d.fillStyle = THEMES[state.themeIdx].css;
    ctx2d.fillRect(0, 0, w, h);
    const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    const fov = Math.min(w, h) * 0.92;
    ctx2d.globalCompositeOperation = IS_VOXEL ? "source-over" : "lighter";
    for (let i = 0; i < N; i++) {
      const x0 = xyzArr[i*3], y0 = xyzArr[i*3+1], z0 = xyzArr[i*3+2];
      const rx = x0 * cy + z0 * sy;
      const rz = -x0 * sy + z0 * cy;
      const ry = y0 * cp - rz * sp;
      const dz = state.dist - (y0 * sp + rz * cp);
      if (dz < 0.3) continue;
      const sx = w * 0.5 + (rx + state.panX) * fov / dz;
      const sy2 = h * 0.5 - (ry + state.panY) * fov / dz;
      const rad = Math.max(1.5, (IS_VOXEL ? 12 : state.ptSize * 0.7) / dz);
      const r = rgbU8[i*3], g = rgbU8[i*3+1], b = rgbU8[i*3+2];
      if (!IS_VOXEL) {
        const grad = ctx2d.createRadialGradient(sx, sy2, 0, sx, sy2, rad);
        grad.addColorStop(0, `rgba(255,250,235,0.95)`);
        grad.addColorStop(0.35, `rgba(${r},${g},${b},0.75)`);
        grad.addColorStop(1, `rgba(${r},${g},${b},0)`);
        ctx2d.fillStyle = grad;
        ctx2d.beginPath(); ctx2d.arc(sx, sy2, rad, 0, Math.PI * 2); ctx2d.fill();
      } else {
        ctx2d.fillStyle = `rgb(${r},${g},${b})`;
        ctx2d.fillRect(sx - rad * 0.5, sy2 - rad * 0.5, rad, rad);
      }
    }
    ctx2d.globalCompositeOperation = "source-over";
  };
}

// Pointer / Wheel / Touch Interaction
let dragging = false, dragMode = "orbit", lastX = 0, lastY = 0;
canvas.addEventListener("contextmenu", e => e.preventDefault());
canvas.addEventListener("pointerdown", e => {
  dragging = true; lastX = e.clientX; lastY = e.clientY;
  dragMode = (e.button === 2 || e.shiftKey) ? "pan" : "orbit";
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener("pointermove", e => {
  if (!dragging) return;
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  lastX = e.clientX; lastY = e.clientY;
  if (dragMode === "orbit") {
    state.yaw += dx * 0.0075;
    state.pitch = Math.max(-1.42, Math.min(1.42, state.pitch + dy * 0.0075));
  } else {
    state.panX += dx * 0.003 * state.dist * 0.35;
    state.panY -= dy * 0.003 * state.dist * 0.35;
  }
});
canvas.addEventListener("pointerup", () => { dragging = false; });
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  state.dist = Math.max(0.85, Math.min(9.5, state.dist * (1 + e.deltaY * 0.001)));
}, { passive: false });
canvas.addEventListener("dblclick", () => {
  state.yaw = -0.45; state.pitch = 0.24; state.dist = IS_VOXEL ? 3.15 : 3.05;
  state.panX = 0; state.panY = 0;
});

// Bind UI Controls
function bindSlider(id, valId, prop, onChange) {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("input", () => {
    const v = parseFloat(el.value);
    state[prop] = v;
    document.getElementById(valId).textContent = v.toFixed(2);
    if (onChange) onChange(v);
  });
}
const selM = document.getElementById("selMotion");
if (selM) {
  selM.addEventListener("change", () => {
    state.motionMode = parseInt(selM.value, 10);
    document.getElementById("valMotion").textContent = selM.options[selM.selectedIndex].text.split(" ")[0];
  });
}
bindSlider("slPtSize", "valPtSize", "ptSize");
bindSlider("slFeather", "valFeather", "feather");
bindSlider("slGlow", "valGlow", "glow");
bindSlider("slVoxScale", "valVoxScale", "voxScale", v => { if (window._rebuildVoxels) window._rebuildVoxels(v); });
bindSlider("slLight", "valLight", "light");
bindSlider("slBevel", "valBevel", "bevel");

document.getElementById("btnAutoRot").onclick = function() {
  state.autoRotate = !state.autoRotate;
  this.classList.toggle("active", state.autoRotate);
  this.textContent = "自动旋转: " + (state.autoRotate ? "开" : "关");
};
document.getElementById("btnGrid").onclick = function() {
  state.showGrid = !state.showGrid;
  this.classList.toggle("active", state.showGrid);
  this.textContent = "3D 网格: " + (state.showGrid ? "开" : "关");
};
document.getElementById("btnTheme").onclick = function() {
  state.themeIdx = (state.themeIdx + 1) % THEMES.length;
  document.body.style.background = THEMES[state.themeIdx].css;
};
document.getElementById("btnReset").onclick = function() {
  state.yaw = -0.45; state.pitch = 0.24; state.dist = IS_VOXEL ? 3.15 : 3.05;
  state.panX = 0; state.panY = 0;
};

// Built-in Blender-Ready .OBJ Downloader right inside the HTML inspector
document.getElementById("btnExportObj").onclick = function() {
  const lines = ["# Exported from Vibe Beat-Sync 3D Inspector (Blender-ready)", "o model"];
  if (IS_VOXEL) {
    const mesh = buildVoxelMesh(1.0);
    for (let i = 0; i < mesh.vertCount; i++) {
      lines.push(`v ${mesh.pos[i*3].toFixed(5)} ${mesh.pos[i*3+1].toFixed(5)} ${mesh.pos[i*3+2].toFixed(5)} ${mesh.col[i*3].toFixed(4)} ${mesh.col[i*3+1].toFixed(4)} ${mesh.col[i*3+2].toFixed(4)}`);
    }
    for (let i = 0; i < mesh.vertCount; i += 3) {
      lines.push(`f ${i+1} ${i+2} ${i+3}`);
    }
  } else {
    for (let i = 0; i < N; i++) {
      lines.push(`v ${xyzArr[i*3].toFixed(5)} ${xyzArr[i*3+1].toFixed(5)} ${xyzArr[i*3+2].toFixed(5)} ${(rgbU8[i*3]/255).toFixed(4)} ${(rgbU8[i*3+1]/255).toFixed(4)} ${(rgbU8[i*3+2]/255).toFixed(4)}`);
    }
  }
  const blob = new Blob([lines.join("\n")], { type: "text/plain" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "__SLUG__.obj";
  a.click();
  URL.revokeObjectURL(a.href);
};

// Main 60fps Loop
let lastTime = performance.now(), frames = 0, fpsAcc = 0;
function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.floor(window.innerWidth * dpr);
  const h = Math.floor(window.innerHeight * dpr);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w; canvas.height = h;
    if (gl) gl.viewport(0, 0, w, h);
  }
  return dpr;
}
function loop(now) {
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;
  frames++; fpsAcc += dt;
  if (fpsAcc >= 0.5) {
    document.getElementById("statFps").textContent = Math.round(frames / fpsAcc);
    frames = 0; fpsAcc = 0;
  }
  state.motionTime += dt;
  if (state.autoRotate && !dragging) state.yaw += dt * 0.36;

  const dpr = resize();
  if (gl) {
    const bg = THEMES[state.themeIdx].bg;
    gl.clearColor(bg[0], bg[1], bg[2], bg[3]);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const proj = mat4Perspective(45 * Math.PI / 180, canvas.width / Math.max(1, canvas.height), 0.1, 40.0);
    const view = buildViewMatrix();
    const mvp = mat4Mul(proj, view);
    renderFrame(mvp, dpr);
  } else {
    renderFrame();
  }
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);
</script>
</body>
</html>
"""


def export_interactive_html(
    data: dict,
    out_html_path: str,
    kind: str = "pointcloud",
    title: str = "3D Model",
    subtitle: str = "可离线交互旋转 · 缩放 · 实时调节光效并导出 Blender .OBJ",
    slug: str = "model",
    max_points: int = 18000,
    seed: int = 42,
) -> dict:
    """Export a 100% offline self-contained interactive HTML5/WebGL 3D viewer."""
    out_p = Path(out_html_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    payload = _pack_model_b64(data, kind=kind, max_points=max_points, seed=seed)
    mode_label = "3D 体素雕塑 · VOXEL" if kind == "voxel" else "3D 虚化发光点云 · POINT CLOUD"

    html = (
        _HTML_TEMPLATE
        .replace("__TITLE__", title)
        .replace("__SUBTITLE__", subtitle)
        .replace("__MODE_LABEL__", mode_label)
        .replace("__SLUG__", slug)
        .replace("__MODEL_JSON__", json.dumps(payload, separators=(",", ":")))
    )
    out_p.write_text(html, encoding="utf-8")
    return {
        "html_path": str(out_p),
        "kind": kind,
        "count": payload["count"],
        "size_kb": round(out_p.stat().st_size / 1024.0, 1),
    }
