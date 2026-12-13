/* Vibe Engine v7.0 Self-Contained WebGL2 3D/2D Game Runtime (Zero External Dependencies) */
(function () {
  "use strict";

  const BUNDLE = window.__VIBE_GAME_BUNDLE__ || {};
  const IR = BUNDLE.ir || {};
  const ASSETS = BUNDLE.assets || {};
  const STYLES = BUNDLE.styles || {};

  function decodeB64(b64) {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  async function decompressZlib(u8) {
    if (typeof DecompressionStream === "function") {
      const ds = new DecompressionStream("deflate");
      const writer = ds.writable.getWriter();
      writer.write(u8);
      writer.close();
      const resp = new Response(ds.readable);
      return new Uint8Array(await resp.arrayBuffer());
    }
    return u8;
  }

  async function decodeAsset(packed) {
    const n = packed.count || 0;
    if (n === 0) return { count: 0, xyz: new Float32Array(0), rgb: new Float32Array(0) };
    const xyzBytes = await decompressZlib(decodeB64(packed.xyz_i16_z));
    const rgbBytes = await decompressZlib(decodeB64(packed.rgb_u8_z));
    const i16 = new Int16Array(xyzBytes.buffer, xyzBytes.byteOffset, n * 3);
    const xyz = new Float32Array(n * 3);
    const unit = packed.scale_unit || 0.001;
    for (let i = 0; i < n * 3; i++) xyz[i] = i16[i] * unit;
    const rgb = new Float32Array(n * 3);
    for (let i = 0; i < n * 3; i++) rgb[i] = rgbBytes[i] / 255.0;
    return {
      count: n,
      xyz,
      rgb,
      kind: packed.kind,
      voxelSize: packed.voxel_size || 0.02,
      boundsMin: packed.bounds_min || [-0.4, 0.0, -0.4],
      boundsMax: packed.bounds_max || [0.4, 1.0, 0.4],
    };
  }

  function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad * 0.5);
    const nf = 1.0 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }

  function mat4LookAt(eye, tgt, up) {
    let fx = tgt[0] - eye[0], fy = tgt[1] - eye[1], fz = tgt[2] - eye[2];
    const fl = Math.hypot(fx, fy, fz) || 1;
    fx /= fl; fy /= fl; fz /= fl;
    let sx = fy * up[2] - fz * up[1], sy = fz * up[0] - fx * up[2], sz = fx * up[1] - fy * up[0];
    const sl = Math.hypot(sx, sy, sz) || 1;
    sx /= sl; sy /= sl; sz /= sl;
    const ux = sy * fz - sz * fy, uy = sz * fx - sx * fz, uz = sx * fy - sy * fx;
    return new Float32Array([
      sx, ux, -fx, 0,
      sy, uy, -fy, 0,
      sz, uz, -fz, 0,
      -(sx * eye[0] + sy * eye[1] + sz * eye[2]),
      -(ux * eye[0] + uy * eye[1] + uz * eye[2]),
      (fx * eye[0] + fy * eye[1] + fz * eye[2]),
      1,
    ]);
  }

  function rayAABB(orig, dir, bmin, bmax) {
    let tmin = 0.0, tmax = 100.0;
    for (let a = 0; a < 3; a++) {
      if (Math.abs(dir[a]) < 1e-6) {
        if (orig[a] < bmin[a] || orig[a] > bmax[a]) return null;
      } else {
        const inv = 1.0 / dir[a];
        let t1 = (bmin[a] - orig[a]) * inv;
        let t2 = (bmax[a] - orig[a]) * inv;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        if (t1 > tmin) tmin = t1;
        if (t2 < tmax) tmax = t2;
        if (tmin > tmax) return null;
      }
    }
    return tmin >= 0 ? tmin : null;
  }

  const AudioFX = {
    ctx: null,
    init() {
      if (!this.ctx && (window.AudioContext || window.webkitAudioContext)) {
        const AC = window.AudioContext || window.webkitAudioContext;
        this.ctx = new AC();
      }
      if (this.ctx && this.ctx.state === "suspended") this.ctx.resume();
    },
    chime(freq = 523.25) {
      this.init();
      if (!this.ctx) return;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, this.ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.5, this.ctx.currentTime + 0.28);
      gain.gain.setValueAtTime(0.16, this.ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, this.ctx.currentTime + 0.35);
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start();
      osc.stop(this.ctx.currentTime + 0.36);
    },
  };

  function drawWargameInset(wgCfg) {
    const wgCanvas = document.getElementById("wg-canvas");
    if (!wgCanvas || !wgCfg) return;
    wgCanvas.style.display = "block";
    const ctx = wgCanvas.getContext("2d");
    const w = wgCanvas.width, h = wgCanvas.height;
    ctx.fillStyle = wgCfg.mapTheme === "topo_day" ? "#E8DEC8" : "#101926";
    ctx.fillRect(0, 0, w, h);
    const sx = w / 1280.0, sy = h / 720.0;

    for (const arrow of (wgCfg.arrows || [])) {
      const pts = arrow.points || [];
      if (pts.length < 2) continue;
      ctx.strokeStyle = arrow.color || "#C81E1E";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(pts[0][0] * sx, pts[0][1] * sy);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0] * sx, pts[i][1] * sy);
      ctx.stroke();
    }
    for (const u of (wgCfg.units || [])) {
      const p = u.position || [0, 0];
      ctx.fillStyle = u.faction === "blue" ? "#1D4ED8" : "#C81E1E";
      ctx.fillRect(p[0] * sx - 5, p[1] * sy - 4, 10, 8);
    }
  }

  async function boot() {
    const canvas = document.getElementById("gl-canvas");
    const gl = canvas.getContext("webgl2", { antialias: true, preserveDrawingBuffer: true });
    if (!gl) {
      document.getElementById("status-lbl").textContent = "WebGL2 不可用";
      return;
    }

    const decodedAssets = {};
    for (const [eid, packed] of Object.entries(ASSETS)) {
      decodedAssets[eid] = await decodeAsset(packed);
    }

    const cubeVerts = new Float32Array([
      0.5,-0.5,-0.5, 1,0,0,  0.5,0.5,-0.5, 1,0,0,  0.5,0.5,0.5, 1,0,0,  0.5,-0.5,0.5, 1,0,0,
     -0.5,-0.5,0.5,-1,0,0, -0.5,0.5,0.5,-1,0,0, -0.5,0.5,-0.5,-1,0,0, -0.5,-0.5,-0.5,-1,0,0,
     -0.5,0.5,-0.5, 0,1,0, -0.5,0.5,0.5, 0,1,0,  0.5,0.5,0.5, 0,1,0,  0.5,0.5,-0.5, 0,1,0,
     -0.5,-0.5,0.5, 0,-1,0,-0.5,-0.5,-0.5,0,-1,0, 0.5,-0.5,-0.5,0,-1,0, 0.5,-0.5,0.5, 0,-1,0,
     -0.5,-0.5,0.5, 0,0,1,  0.5,-0.5,0.5, 0,0,1,  0.5,0.5,0.5, 0,0,1, -0.5,0.5,0.5, 0,0,1,
      0.5,-0.5,-0.5,0,0,-1,-0.5,-0.5,-0.5,0,0,-1,-0.5,0.5,-0.5,0,0,-1, 0.5,0.5,-0.5,0,0,-1,
    ]);
    const cubeIdx = new Uint16Array([
      0,1,2,0,2,3, 4,5,6,4,6,7, 8,9,10,8,10,11,
      12,13,14,12,14,15, 16,17,18,16,18,19, 20,21,22,20,22,23
    ]);

    function compileShader(type, src) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return s;
    }
    function createProgram(vs, fs) {
      const p = gl.createProgram();
      gl.attachShader(p, compileShader(gl.VERTEX_SHADER, vs));
      gl.attachShader(p, compileShader(gl.FRAGMENT_SHADER, fs));
      gl.linkProgram(p);
      return p;
    }

    const voxProg = createProgram(
      `#version 300 es
      layout(location=0) in vec3 inPos;
      layout(location=1) in vec3 inNorm;
      layout(location=2) in vec3 instPos;
      layout(location=3) in vec3 instCol;
      uniform mat4 uView, uProj;
      uniform vec3 uObjPos;
      uniform float uObjScale, uVoxSize;
      out vec3 vWPos, vNorm, vLNorm, vCol;
      void main() {
        vec3 wp = uObjPos + (inPos * (uVoxSize * 1.035) + instPos) * uObjScale;
        vWPos = wp; vNorm = inNorm; vLNorm = inNorm; vCol = instCol;
        gl_Position = uProj * uView * vec4(wp, 1.0);
      }`,
      `#version 300 es
      precision highp float;
      in vec3 vWPos, vNorm, vLNorm, vCol;
      uniform vec3 uPtPos, uPtCol;
      uniform float uPtInt, uPtRad, uHighlight;
      out vec4 oCol;
      void main() {
        float fw = 0.96;
        if (vLNorm.y > 0.5) fw = 1.15;
        else if (vLNorm.y < -0.5) fw = 0.65;
        else if (abs(vLNorm.x) > 0.5) fw = 0.78;
        vec3 base = vCol * fw;
        vec3 L = normalize(vec3(0.4, 0.8, 0.4));
        vec3 lit = base * (0.45 + 0.65 * max(dot(vNorm, L), 0.0));
        float dist = length(uPtPos - vWPos);
        if (dist < uPtRad) {
          float att = pow(clamp(1.0 - dist / uPtRad, 0.0, 1.0), 2.0) * uPtInt;
          lit += base * uPtCol * max(dot(vNorm, normalize(uPtPos - vWPos)), 0.0) * att;
        }
        lit += vec3(0.25, 0.2, 0.05) * uHighlight;
        oCol = vec4(clamp(lit, 0.0, 1.0), 1.0);
      }`
    );

    const pcProg = createProgram(
      `#version 300 es
      layout(location=0) in vec3 inPos;
      layout(location=1) in vec3 inCol;
      uniform mat4 uView, uProj;
      uniform vec3 uObjPos;
      uniform float uObjScale;
      out vec3 vCol;
      void main() {
        vCol = inCol;
        gl_Position = uProj * uView * vec4(uObjPos + inPos * uObjScale, 1.0);
        gl_PointSize = 4.5;
      }`,
      `#version 300 es
      precision highp float;
      in vec3 vCol;
      out vec4 oCol;
      void main() {
        float d = length(gl_PointCoord - vec2(0.5)) * 2.0;
        if (d > 1.0) discard;
        float a = pow(1.0 - d, 2.0) * 0.9;
        oCol = vec4(vCol * a, a);
      }`
    );

    const cubeVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, cubeVbo);
    gl.bufferData(gl.ARRAY_BUFFER, cubeVerts, gl.STATIC_DRAW);
    const cubeIbo = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, cubeIbo);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, cubeIdx, gl.STATIC_DRAW);

    const gpuMeshes = [];
    const colliders = [];
    for (const ent of (IR.entities || [])) {
      const da = decodedAssets[ent.element_id];
      if (!da || da.count === 0) continue;
      const p = ent.position || [0, 0, 0];
      const sc = ent.scale || 1.0;
      if (da.kind === "voxel") {
        const vao = gl.createVertexArray();
        gl.bindVertexArray(vao);
        gl.bindBuffer(gl.ARRAY_BUFFER, cubeVbo);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, cubeIbo);

        const posBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.bufferData(gl.ARRAY_BUFFER, da.xyz, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(2);
        gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 12, 0);
        gl.vertexAttribDivisor(2, 1);

        const colBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
        gl.bufferData(gl.ARRAY_BUFFER, da.rgb, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(3);
        gl.vertexAttribPointer(3, 3, gl.FLOAT, false, 12, 0);
        gl.vertexAttribDivisor(3, 1);

        gpuMeshes.push({ kind: "voxel", vao, count: da.count, voxSize: da.voxelSize, ent });
        if (ent.collider !== false) {
          colliders.push({
            id: ent.id || ent.element_id,
            bmin: [p[0] + da.boundsMin[0] * sc, p[1] + da.boundsMin[1] * sc, p[2] + da.boundsMin[2] * sc],
            bmax: [p[0] + da.boundsMax[0] * sc, p[1] + da.boundsMax[1] * sc, p[2] + da.boundsMax[2] * sc],
          });
        }
      } else {
        const vao = gl.createVertexArray();
        gl.bindVertexArray(vao);
        const posBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.bufferData(gl.ARRAY_BUFFER, da.xyz, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);

        const colBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, colBuf);
        gl.bufferData(gl.ARRAY_BUFFER, da.rgb, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 12, 0);
        gpuMeshes.push({ kind: "point_cloud", vao, count: da.count, ent });
      }
    }

    const player = {
      pos: [...(IR.player?.position || [0, 0.9, 3.8])],
      velY: 0,
      yaw: 0,
      pitch: -0.1,
      tpsArm: 4.0,
      rtsHeight: 8.5,
      lit: false,
      lightMult: 1.0,
      selectedId: null,
      styleId: IR.style_id || "epic_sacred_cosmos",
      ctrlMode: IR.controller || "FPS",
    };
    const keys = {};
    let inspVisible = false;

    const ctrlSelect = document.getElementById("ctrl-select");
    if (ctrlSelect) {
      ctrlSelect.value = player.ctrlMode;
      ctrlSelect.addEventListener("change", () => { player.ctrlMode = ctrlSelect.value; });
    }

    window.addEventListener("keydown", (e) => {
      keys[e.code] = true;
      const ctrlMap = { F1: "FPS", F2: "TPS", F3: "RTS", F4: "2D", F5: "FreeCam" };
      if (ctrlMap[e.code]) {
        e.preventDefault();
        player.ctrlMode = ctrlMap[e.code];
        if (ctrlSelect) ctrlSelect.value = player.ctrlMode;
      } else if (e.code === "KeyE") {
        player.lit = true;
        AudioFX.chime(587.33);
        document.getElementById("status-lbl").textContent = "圣火已点燃！";
      } else if (e.code === "F12") {
        e.preventDefault();
        inspVisible = !inspVisible;
        document.getElementById("inspector").style.display = inspVisible ? "block" : "none";
      }
    });
    window.addEventListener("keyup", (e) => { keys[e.code] = false; });

    canvas.addEventListener("wheel", (e) => {
      if (player.ctrlMode === "TPS") player.tpsArm = Math.max(1.2, Math.min(8.5, player.tpsArm + e.deltaY * 0.005));
      if (player.ctrlMode === "RTS") player.rtsHeight = Math.max(2.5, Math.min(20.0, player.rtsHeight + e.deltaY * 0.01));
    }, { passive: true });

    canvas.addEventListener("click", (e) => {
      AudioFX.init();
      // Raycast mouse picking on click
      const aspect = canvas.width / Math.max(1, canvas.height);
      const nx = (2.0 * e.clientX) / canvas.width - 1.0;
      const ny = 1.0 - (2.0 * e.clientY) / canvas.height;
      const fwd = [Math.cos(player.pitch) * (-Math.sin(player.yaw)), Math.sin(player.pitch), Math.cos(player.pitch) * (-Math.cos(player.yaw))];
      const right = [Math.cos(player.yaw), 0, -Math.sin(player.yaw)];
      const tanFov = Math.tan((25 * Math.PI) / 180);
      const rdir = [
        fwd[0] + right[0] * nx * tanFov * aspect,
        fwd[1] + ny * tanFov,
        fwd[2] + right[2] * nx * tanFov * aspect,
      ];
      let bestT = 1e9, bestId = null;
      for (const c of colliders) {
        const hitT = rayAABB(player.pos, rdir, c.bmin, c.bmax);
        if (hitT !== null && hitT < bestT) { bestT = hitT; bestId = c.id; }
      }
      if (bestId) {
        player.selectedId = bestId;
        document.getElementById("status-lbl").textContent = "已拾取实体: " + bestId;
      }
      if (player.ctrlMode === "FPS" && canvas.requestPointerLock) canvas.requestPointerLock();
    });

    window.addEventListener("mousemove", (e) => {
      if (document.pointerLockElement === canvas || e.buttons === 1) {
        player.yaw -= e.movementX * 0.0025;
        player.pitch = Math.max(-1.45, Math.min(1.45, player.pitch - e.movementY * 0.0025));
      }
    });

    const styleSel = document.getElementById("style-select");
    Object.keys(STYLES).forEach((sid) => {
      const opt = document.createElement("option");
      opt.value = sid;
      opt.textContent = sid;
      if (sid === player.styleId) opt.selected = true;
      styleSel.appendChild(opt);
    });
    styleSel.addEventListener("change", () => { player.styleId = styleSel.value; });

    const lightSlider = document.getElementById("light-slider");
    if (lightSlider) lightSlider.addEventListener("input", () => { player.lightMult = parseFloat(lightSlider.value); });

    const btnIgnite = document.getElementById("btn-ignite");
    if (btnIgnite) btnIgnite.addEventListener("click", () => { player.lit = true; AudioFX.chime(659.25); });

    const btnShot = document.getElementById("btn-shot");
    if (btnShot) btnShot.addEventListener("click", () => {
      const a = document.createElement("a");
      a.download = "vibe_screenshot.png";
      a.href = canvas.toDataURL("image/png");
      a.click();
    });

    const btnJson = document.getElementById("btn-json");
    if (btnJson) btnJson.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(IR, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.download = "level_export.vgame.json";
      a.href = URL.createObjectURL(blob);
      a.click();
    });

    // DialogueBox typewriter from IR.ui.dialogue
    const dlgBox = document.getElementById("dialogue-box");
    const dlgData = IR.ui?.dialogue;
    if (dlgBox && dlgData) {
      dlgBox.style.display = "block";
      document.getElementById("dlg-speaker").textContent = dlgData.speaker || "祭司";
      const fullTxt = dlgData.text || "";
      let shown = 0;
      const timer = setInterval(() => {
        shown = Math.min(fullTxt.length, shown + 1);
        document.getElementById("dlg-text").textContent = fullTxt.slice(0, shown);
        if (shown >= fullTxt.length) clearInterval(timer);
      }, 35);
      document.getElementById("dlg-close").addEventListener("click", () => { dlgBox.style.display = "none"; });
    }

    if (IR.wargame) drawWargameInset(IR.wargame);

    let touchMove = [0, 0];
    const pad = document.getElementById("touch-pad");
    if (pad) {
      pad.addEventListener("touchmove", (e) => {
        const t = e.touches[0];
        const r = pad.getBoundingClientRect();
        touchMove = [(t.clientX - (r.left + r.width / 2)) / 40, (t.clientY - (r.top + r.height / 2)) / 40];
      });
      pad.addEventListener("touchend", () => { touchMove = [0, 0]; });
    }

    function collidesAny(nx, ny, nz, rad) {
      for (const c of colliders) {
        if (nx + rad > c.bmin[0] && nx - rad < c.bmax[0] &&
            ny + 0.6 > c.bmin[1] && ny - 0.6 < c.bmax[1] &&
            nz + rad > c.bmin[2] && nz - rad < c.bmax[2]) {
          return true;
        }
      }
      return false;
    }

    // Optional Three.js-compatible facade if --web-runtime threejs
    window.VIBE_THREE = {
      Scene: function () { return { meshes: gpuMeshes, colliders }; },
      PerspectiveCamera: function (fov) { return { fov, position: player.pos }; },
      WebGLRenderer: function () { return { domElement: canvas, gl }; },
    };

    let lastT = performance.now();
    function frame(now) {
      const dt = Math.min(0.05, (now - lastT) / 1000);
      lastT = now;

      if (canvas.width !== window.innerWidth || canvas.height !== window.innerHeight) {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
      }

      const vx = (keys["KeyD"] || keys["ArrowRight"] ? 1 : 0) - (keys["KeyA"] || keys["ArrowLeft"] ? 1 : 0) + touchMove[0];
      const vz = (keys["KeyW"] || keys["ArrowUp"] ? 1 : 0) - (keys["KeyS"] || keys["ArrowDown"] ? 1 : 0) - touchMove[1];
      const spd = (keys["ShiftLeft"] ? 7.2 : 4.2) * dt;
      const fx = -Math.sin(player.yaw), fz = -Math.cos(player.yaw);
      const rx = Math.cos(player.yaw), rz = -Math.sin(player.yaw);

      if (player.ctrlMode === "FreeCam") {
        const vy = (keys["Space"] ? 1 : 0) - (keys["KeyC"] ? 1 : 0);
        player.pos[0] += (rx * vx + fx * vz) * spd;
        player.pos[1] += vy * spd;
        player.pos[2] += (rz * vx + fz * vz) * spd;
      } else {
        const nx = player.pos[0] + (rx * vx + fx * vz) * spd;
        const nz = player.pos[2] + (rz * vx + fz * vz) * spd;
        if (!collidesAny(nx, player.pos[1], player.pos[2], 0.35)) player.pos[0] = nx;
        if (!collidesAny(player.pos[0], player.pos[1], nz, 0.35)) player.pos[2] = nz;
        if (keys["Space"] && player.pos[1] <= 0.92) player.velY = 4.6;
        player.velY -= 9.81 * dt;
        player.pos[1] = Math.max(0.9, player.pos[1] + player.velY * dt);
        if (player.pos[1] <= 0.9) player.velY = 0;
      }

      const stProf = STYLES[player.styleId] || { bg_rgb: [0.035, 0.051, 0.086] };
      const bg = stProf.bg_rgb || [0.035, 0.051, 0.086];
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clearColor(bg[0], bg[1], bg[2], 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);

      let eye = [...player.pos];
      let target = [
        player.pos[0] + Math.cos(player.pitch) * (-Math.sin(player.yaw)),
        player.pos[1] + Math.sin(player.pitch),
        player.pos[2] + Math.cos(player.pitch) * (-Math.cos(player.yaw)),
      ];
      if (player.ctrlMode === "TPS") {
        let arm = player.tpsArm;
        const back = [Math.sin(player.yaw), 0.35, Math.cos(player.yaw)];
        for (const c of colliders) {
          const hit = rayAABB([player.pos[0], player.pos[1] + 0.5, player.pos[2]], back, c.bmin, c.bmax);
          if (hit !== null && hit < arm) arm = Math.max(0.6, hit - 0.25);
        }
        eye = [player.pos[0] + back[0] * arm, player.pos[1] + 0.8 + back[1] * arm, player.pos[2] + back[2] * arm];
        target = [player.pos[0], player.pos[1] + 0.5, player.pos[2]];
      } else if (player.ctrlMode === "RTS") {
        eye = [player.pos[0], player.rtsHeight, player.pos[2] + 3.5];
        target = [player.pos[0], 0.0, player.pos[2]];
      } else if (player.ctrlMode === "2D") {
        eye = [player.pos[0], player.pos[1] + 0.4, 6.0];
        target = [player.pos[0], player.pos[1] + 0.4, 0.0];
      }

      const view = mat4LookAt(eye, target, [0, 1, 0]);
      const proj = mat4Perspective((50 * Math.PI) / 180, canvas.width / Math.max(1, canvas.height), 0.05, 200);
      const ptInt = ((player.lit ? 3.8 : 1.4) + Math.sin(now * 0.008) * 0.35) * player.lightMult;

      gl.useProgram(voxProg);
      gl.uniformMatrix4fv(gl.getUniformLocation(voxProg, "uView"), false, view);
      gl.uniformMatrix4fv(gl.getUniformLocation(voxProg, "uProj"), false, proj);
      gl.uniform3f(gl.getUniformLocation(voxProg, "uPtPos"), 0.0, 1.35, 0.0);
      gl.uniform3f(gl.getUniformLocation(voxProg, "uPtCol"), 1.0, 0.6, 0.14);
      gl.uniform1f(gl.getUniformLocation(voxProg, "uPtInt"), ptInt);
      gl.uniform1f(gl.getUniformLocation(voxProg, "uPtRad"), 9.5);

      for (const m of gpuMeshes) {
        if (m.kind !== "voxel") continue;
        const p = m.ent.position || [0, 0, 0];
        const eid = m.ent.id || m.ent.element_id;
        gl.uniform3f(gl.getUniformLocation(voxProg, "uObjPos"), p[0], p[1], p[2]);
        gl.uniform1f(gl.getUniformLocation(voxProg, "uObjScale"), m.ent.scale || 1.0);
        gl.uniform1f(gl.getUniformLocation(voxProg, "uVoxSize"), m.voxSize);
        gl.uniform1f(gl.getUniformLocation(voxProg, "uHighlight"), eid === player.selectedId ? 1.0 : 0.0);
        gl.bindVertexArray(m.vao);
        gl.drawElementsInstanced(gl.TRIANGLES, 36, gl.UNSIGNED_SHORT, 0, m.count);
      }

      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.depthMask(false);
      gl.useProgram(pcProg);
      gl.uniformMatrix4fv(gl.getUniformLocation(pcProg, "uView"), false, view);
      gl.uniformMatrix4fv(gl.getUniformLocation(pcProg, "uProj"), false, proj);
      for (const m of gpuMeshes) {
        if (m.kind !== "point_cloud") continue;
        const p = m.ent.position || [0, 0, 0];
        gl.uniform3f(gl.getUniformLocation(pcProg, "uObjPos"), p[0], p[1], p[2]);
        gl.uniform1f(gl.getUniformLocation(pcProg, "uObjScale"), m.ent.scale || 1.0);
        gl.bindVertexArray(m.vao);
        gl.drawArrays(gl.POINTS, 0, m.count);
      }
      gl.depthMask(true);
      gl.disable(gl.BLEND);

      if (inspVisible) {
        document.getElementById("insp-info").textContent =
          `Ctrl: ${player.ctrlMode} | Pos: (${player.pos.map((v) => v.toFixed(2)).join(", ")}) | Colliders: ${colliders.length} | Style: ${player.styleId}`;
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  window.addEventListener("DOMContentLoaded", boot);
})();
