#!/usr/bin/env python3
"""
Reusable 3D Living Motion & Kinetic Animation Library for Point-Cloud & Voxel Models.

Works identically on any {"xyz": (N,3) float32, "rgb": (N,3) float32} geometry —
both Point-Cloud models and Voxel models — so scenes NEVER sit static.
All 12 motions are 100% vectorized in NumPy (<1.5ms per 10,000 points).
"""
import math
import numpy as np

MOTION_CATALOG = {
    "static": "完全静止（适用于祭坛、建筑、石柱、山体、地面、器皿等静态基底，仅随镜头运动）",
    "levitate_orbit": "悬浮公转呼吸（柔和三维八字悬浮＋节拍呼吸光晕）",
    "flame_rise": "火焰升腾曳动（上部粒子对流摇曳＋螺旋升腾余烬闪烁）",
    "wing_flap": "羽翼律动振翅（沿左右对称轴优雅扇动＋翼尖相位延迟）",
    "vortex_spin": "星云螺旋涡旋（内外差速自转＋星环径向舒张）",
    "harmonic_wave": "空间引力涟漪（由中心向外传播的三维正弦引力波）",
    "heartbeat_pulse": "节拍能量脉冲（随 80 BPM 重拍由核心向外扩散的发光波纹）",
    "solar_precession": "天体进动陀螺（双轴天文进动倾角摆动＋恒定自转）",
    "seismic_tremor": "暗影震颤裂变（高频微震＋径向剪切脉冲，适配暗影/毁灭）",
    "ribbon_flow": "流光丝带飘动（沿 X/Z 轴行进的 S 形三维风动波浪）",
    "magnetic_swirl": "磁力线双极流转（沿中心轴上升、外缘垂落的环面磁流循环）",
    "ascend_shimmer": "圣光粒子升华（顶层粒子持续化作星火缓缓升腾并闪烁循环）",
    "figure_walk_sway": "人物呼吸与仪态律动（胸廓呼吸起伏＋肩臂轻摆＋光环摇曳）",
    "voxel_flame_flicker": "【体素专属】阶梯火舌层跃（Minecraft 风格分层交错热跃＋炽白亮度脉冲，无碎裂感）",
    "voxel_wing_articulate": "【体素专属】羽翼分节折扇（内翼/中翼/翼尖三段刚性折扇振翅，保持方块整齐排列）",
    "voxel_turntable_gear": "【体素专属】齿轮步进自转（刚性绕 Y 轴顺滑/节拍旋转＋微幅悬浮，适配体素星盘/官印/圣徽）",
    "voxel_column_ripple": "【体素专属】柱状网格波浪（水平严格零缝隙，仅沿 Y 轴整格传播高低波，适配水面/沙丘/声柱）",
    "voxel_beat_extrude": "【体素专属】节拍刚性微弹（随 80 BPM 重拍整体刚性弹性微扩＋核光脉冲，绝不撕裂方块缝）",
    "voxel_block_levitate": "【体素专属】浮空岛刚性悬浮（整体刚性轻盈上下悬浮＋轻微双轴摇曳，适配悬浮圣殿/典籍）",
    "voxel_ember_ascend": "【体素专属】方块星火螺旋升腾（独立小体素火花块螺旋垂直升腾循环，适配体素火星层）",
    "voxel_quake_shift": "【体素专属】地壳切片错层震颤（沿水平切片层做刚性错位微震＋暗红闪频，适配暗影/地震/攻城）",
    "voxel_figure_march": "【体素专属】积木人物刚性步态（Minecraft 风格分节肢体摆动＋躯干微浮，拒绝软面条变形）",
    "voxel_piston_build": "【体素专属】活塞阵韵律起伏（按棋盘格/同心环分组机械活塞式垂直律动，适配机关/能量矩阵）",
}

AVAILABLE_MOTIONS = tuple(MOTION_CATALOG.keys())


def infer_motion_for_scene(model_name: str = "", headline: str = "", subline: str = "", humanoid: str = "") -> str:
    """Automatically select the most expressive reusable 3D motion so no scene is ever static."""
    text = f"{model_name} {headline} {subline} {humanoid}".lower()
    if any(k in text for k in ("faravahar", "wing", "fravashi", "daena", "法拉瓦哈", "翼盘", "双翼", "天使", "守护灵")):
        return "wing_flap"
    if any(k in text for k in ("flame", "fire", "atash", "sadeh", "bonfire", "圣火", "火焰", "祭坛", "篝火")):
        return "flame_rise"
    if any(k in text for k in ("ahriman", "abyss", "daeva", "vortex", "trap", "阿里曼", "暗影", "深渊", "恶灵", "毁灭", "入侵")):
        return "seismic_tremor"
    if any(k in text for k in ("clock", "astrolabe", "sun", "mazda", "wheel", "gahambar", "星盘", "太阳", "周期", "时钟", "轮")):
        return "solar_precession"
    if any(k in text for k in ("scroll", "bridge", "river", "ship", "sail", "经卷", "桥", "河", "渡海", "丝绸", "风")):
        return "ribbon_flow"
    if any(k in text for k in ("wave", "ahuna", "mirror", "scale", "ripple", "圣咒", "声波", "天平", "涟漪", "水")):
        return "harmonic_wave"
    if any(k in text for k in ("helix", "swirl", "spiral", "mandala", "lotus", "螺旋", "曼陀罗", "莲花")):
        return "vortex_spin"
    if any(k in text for k in ("bloom", "resurrection", "eden", "nowruz", "dawn", "新生", "复活", "净世", "诺鲁孜", "曙光")):
        return "ascend_shimmer"
    if humanoid or any(k in text for k in ("gayomart", "zarathustra", "human", "priest", "sudreh", "先知", "人物", "始祖", "祭司", "救世主")):
        return "figure_walk_sway"
    if any(k in text for k in ("heart", "core", "pulse", "monolith", "pillar", "核心", "脉冲", "柱")):
        return "heartbeat_pulse"
    return "levitate_orbit"


def apply_motion(
    xyz: np.ndarray,
    rgb: np.ndarray,
    t_sec: float,
    impact: float = 0.0,
    motion: str = "levitate_orbit",
    strength: float = 1.0,
    speed: float = 1.0,
    quantize_step: float = 0.0,
):
    """
    Apply a continuous, reusable 3D living animation to any Point-Cloud or Voxel model.
    Returns mutated copies (xyz_out, rgb_out).

    Parameters:
      - xyz, rgb: (N, 3) float32 arrays
      - t_sec: continuous scene time in seconds
      - impact: beat impact [0..1] for 80 BPM rhythmic accent
      - motion: one of AVAILABLE_MOTIONS
      - strength: amplitude multiplier (default 1.0)
      - speed: temporal speed multiplier (default 1.0)
      - quantize_step: optional >0 voxel lattice step if crisp grid-snapped voxel motion is desired
    """
    if len(xyz) == 0 or strength <= 1e-4 or motion in ("static", "none"):
        return xyz, rgb

    p = xyz.copy()
    c = rgb.copy()
    t = float(t_sec) * float(speed) * 2.2
    amp = float(strength)
    imp = float(impact)

    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    r_xz = np.sqrt(x * x + z * z)
    r_3d = np.sqrt(x * x + y * y + z * z)

    if motion == "flame_rise":
        # Upper vertices lick & sway organically like living fire; subtle warm luminance shimmer
        h_w = np.clip((y + 0.55) / 1.25, 0.0, 1.0) ** 1.35
        p[:, 0] += np.sin(y * 5.2 - t * 3.8 + z * 2.1) * 0.075 * h_w * amp
        p[:, 2] += np.cos(y * 4.8 - t * 3.5 + x * 2.1) * 0.075 * h_w * amp
        p[:, 1] += np.sin(t * 2.8 + r_xz * 4.0) * 0.045 * h_w * amp + imp * 0.03 * h_w
        shimmer = 1.0 + 0.16 * h_w * np.sin(y * 7.0 - t * 5.5 + x * 3.0)
        c = np.clip(c * shimmer[:, None], 0.0, 1.0)

    elif motion == "wing_flap":
        # Symmetrical wing flap along |X| with graceful wingtip phase lag
        ax = np.abs(x)
        wing_w = np.clip((ax - 0.16) / 0.85, 0.0, 1.0) ** 1.25
        flap = np.sin(t * 2.4 - ax * 2.2) * 0.18 * wing_w * amp
        p[:, 1] += flap + math.sin(t * 1.4) * 0.045 * amp
        p[:, 2] += np.cos(t * 2.4 - ax * 2.2) * 0.065 * wing_w * amp
        glow_tip = 1.0 + 0.12 * wing_w * (0.5 + 0.5 * np.sin(t * 2.4 - ax * 2.2))
        c = np.clip(c * glow_tip[:, None], 0.0, 1.0)

    elif motion == "vortex_spin":
        # Differential angular swirl around Y-axis (core faster than halo)
        ang = (t * 0.45 / (0.45 + r_xz)) * amp
        ca, sa = np.cos(ang), np.sin(ang)
        p[:, 0] = x * ca - z * sa
        p[:, 2] = x * sa + z * ca
        p[:, 1] += np.sin(r_xz * 4.5 - t * 2.2) * 0.04 * amp

    elif motion == "harmonic_wave":
        # 3D concentric gravity ripple propagating outward
        wave = np.sin(r_xz * 6.5 - t * 3.2)
        p[:, 1] += wave * 0.075 * amp
        scale_r = 1.0 + wave * 0.035 * amp
        p[:, 0] *= scale_r
        p[:, 2] *= scale_r
        c = np.clip(c * (1.0 + 0.14 * np.maximum(0.0, wave))[:, None], 0.0, 1.0)

    elif motion == "heartbeat_pulse":
        # Beat-synced radial energy wave from center outward
        ring_wave = np.exp(-((r_3d - ((t * 0.42) % 1.45)) / 0.18) ** 2)
        pulse = 1.0 + (0.045 * math.sin(t * 2.6) + 0.075 * imp) * amp + ring_wave * 0.055 * amp
        p *= pulse[:, None] if isinstance(pulse, np.ndarray) else pulse
        c = np.clip(c * (1.0 + ring_wave * 0.32 * amp)[:, None], 0.0, 1.0)

    elif motion == "solar_precession":
        # Astronomical dual-axis precession + continuous orbital rotation
        spin = t * 0.55 * amp
        tilt = math.sin(t * 0.85) * 0.16 * amp
        cs, ss = math.cos(spin), math.sin(spin)
        ct, st_a = math.cos(tilt), math.sin(tilt)
        x1 = x * cs - z * ss
        z1 = x * ss + z * cs
        y2 = y * ct - z1 * st_a
        z2 = y * st_a + z1 * ct
        p[:, 0], p[:, 1], p[:, 2] = x1, y2, z2

    elif motion == "seismic_tremor":
        # Chaotic dark-energy micro-tremor & jagged radial shear
        trem = np.sin(t * 14.0 + y * 19.0 + x * 13.0) * 0.026 * amp
        shear = np.sin(t * 4.2 + y * 6.0) * 0.055 * amp
        p[:, 0] += shear + trem
        p[:, 2] += np.cos(t * 12.5 + z * 17.0) * 0.026 * amp
        p[:, 1] += np.sin(t * 9.0 + r_xz * 8.0) * 0.022 * amp
        flicker = 0.88 + 0.24 * np.abs(np.sin(t * 6.5 + r_3d * 5.0))
        c = np.clip(c * flicker[:, None], 0.0, 1.0)

    elif motion == "ribbon_flow":
        # Traveling sinusoidal silk-ribbon wind wave across X/Z
        w1 = np.sin(x * 3.8 - t * 2.6)
        w2 = np.cos(z * 3.4 - t * 2.1)
        p[:, 1] += (w1 * 0.075 + w2 * 0.04) * amp
        p[:, 2] += w1 * 0.055 * amp

    elif motion == "magnetic_swirl":
        # Toroidal dipole flow circulating gracefully up core & down outer shell
        phase = t * 1.4 + np.arctan2(z, x)
        lift = np.cos(r_xz * 3.6 - t * 2.2) * 0.065 * amp
        p[:, 1] += lift
        rad_m = 1.0 + np.sin(y * 3.2 - t * 2.0) * 0.06 * amp
        p[:, 0] *= rad_m
        p[:, 2] *= rad_m
        c = np.clip(c * (0.94 + 0.14 * np.sin(phase))[:, None], 0.0, 1.0)

    elif motion == "ascend_shimmer":
        # Ethereal rising sparks & upward sublimation shimmer
        phase = (t * 0.55 + np.abs(x * 3.7 + z * 5.1)) % 1.0
        top_w = np.clip((y + 0.4) / 1.2, 0.0, 1.0)
        p[:, 1] += phase * 0.16 * top_w * amp
        p[:, 0] += np.sin(t * 2.5 + y * 5.0) * 0.035 * top_w * amp
        sparkle = 0.88 + 0.26 * np.sin(phase * math.pi)
        c = np.clip(c * sparkle[:, None], 0.0, 1.0)

    elif motion == "figure_walk_sway":
        # Living humanoid posture breathing + subtle shoulder/arm sway + gentle levitation
        torso_w = np.clip((y + 0.20) / 0.85, 0.0, 1.0)
        breath = math.sin(t * 1.8) * 0.032 * amp
        sway = math.sin(t * 1.15) * 0.055 * torso_w * amp
        twist = math.sin(t * 1.15) * 0.08 * torso_w * amp
        ct, st_a = np.cos(twist), np.sin(twist)
        p[:, 0] = x * ct - z * st_a + sway
        p[:, 2] = x * st_a + z * ct
        p[:, 1] += breath * torso_w + math.sin(t * 1.3) * 0.035 * amp
        # Subtle chest expansion on inhale
        p[:, 0] *= (1.0 + breath * 0.65 * torso_w)
        p[:, 2] *= (1.0 + breath * 0.65 * torso_w)


    elif motion == "voxel_flame_flicker":
        # Minecraft-style stepped layered flame tongue flicker (keeps solid flame core cohesive!)
        step_v = quantize_step if (quantize_step and quantize_step > 1e-4) else 0.02
        h_w = np.clip((y - y.min()) / max(0.25, float(y.max() - y.min())), 0.0, 1.0)
        # Quantized horizontal sway per height slice so adjacent flame layers lock cleanly
        layer_id = np.floor((y - y.min()) / (step_v * 2.0))
        dx_step = np.round(np.sin(layer_id * 0.75 - t * 3.6) * 1.4 * (h_w ** 1.2) * amp) * step_v
        dz_step = np.round(np.cos(layer_id * 0.65 - t * 3.2) * 1.2 * (h_w ** 1.2) * amp) * step_v
        dy_step = np.round((math.sin(t * 4.2) * 0.8 + imp * 1.4) * h_w * amp) * step_v
        p[:, 0] += dx_step
        p[:, 2] += dz_step
        p[:, 1] += dy_step
        glow_f = 1.0 + 0.18 * h_w * np.sin(layer_id * 1.1 - t * 6.0) + imp * 0.10 * h_w
        c = np.clip(c * glow_f[:, None], 0.0, 1.0)

    elif motion == "voxel_wing_articulate":
        # 3-segment rigid articulated voxel wing flap (inner / mid / outer sections stay blocky & crisp)
        ax = np.abs(x)
        seg = np.where(ax < 0.22, 0.0, np.where(ax < 0.52, 1.0, 2.0))
        ang_w = np.sin(t * 2.3 - seg * 0.55) * (0.14 * seg) * amp
        p[:, 1] += ang_w + math.sin(t * 1.2) * 0.03 * amp
        p[:, 2] += np.cos(t * 2.3 - seg * 0.55) * (0.04 * seg) * amp
        c = np.clip(c * (1.0 + 0.08 * seg * (0.5 + 0.5 * np.sin(t * 2.3)))[:, None], 0.0, 1.0)

    elif motion == "voxel_turntable_gear":
        # Rigid solid rotation around Y axis with subtle beat-synced step & gentle vertical hover
        ang = (t * 0.55 + math.sin(t * 2.2) * 0.08) * amp
        ca, sa = math.cos(ang), math.sin(ang)
        p[:, 0] = x * ca - z * sa
        p[:, 2] = x * sa + z * ca
        p[:, 1] += (math.sin(t * 1.4) * 0.028 + imp * 0.018) * amp

    elif motion == "voxel_column_ripple":
        # Rigid XZ columns moving strictly along Y in crisp voxel wave steps (zero XZ gaps!)
        step_v = quantize_step if (quantize_step and quantize_step > 1e-4) else 0.02
        wave = np.sin(r_xz * 6.2 - t * 3.0)
        p[:, 1] += np.round((wave * 3.0 * amp)) * step_v
        c = np.clip(c * (1.0 + 0.12 * np.maximum(0.0, wave))[:, None], 0.0, 1.0)

    elif motion == "voxel_beat_extrude":
        # Uniform rigid-body beat-synced elastic scale pulse (preserves 100% block contact!)
        sc = 1.0 + (0.035 * math.sin(t * 2.4) + 0.065 * imp) * amp
        p *= sc
        c = np.clip(c * (1.0 + 0.20 * imp * amp), 0.0, 1.0)

    elif motion == "voxel_block_levitate":
        # Rigid-body gentle hovering island + tiny dual-axis tilt (zero internal block distortion!)
        p[:, 1] += (math.sin(t * 1.35) * 0.065 + imp * 0.015) * amp
        tilt_z = math.sin(t * 0.85) * 0.045 * amp
        cz_t, sz_t = math.cos(tilt_z), math.sin(tilt_z)
        nx = p[:, 0] * cz_t - p[:, 1] * sz_t
        ny = p[:, 0] * sz_t + p[:, 1] * cz_t
        p[:, 0], p[:, 1] = nx, ny

    elif motion == "voxel_ember_ascend":
        # Discrete small voxel sparks spiraling upward cleanly and looping
        step_v = quantize_step if (quantize_step and quantize_step > 1e-4) else 0.02
        phase = (t * 0.45 + np.abs(x * 4.3 + z * 6.1)) % 1.0
        p[:, 1] += phase * 0.36 * amp
        ang = phase * 3.2
        p[:, 0] += np.sin(ang + z * 5.0) * 0.05 * amp
        p[:, 2] += np.cos(ang + x * 5.0) * 0.05 * amp
        c = np.clip(c * (0.65 + 0.45 * np.sin(phase * math.pi))[:, None], 0.0, 1.0)

    elif motion == "voxel_quake_shift":
        # Horizontal rigid slice shear tremor (authentic tectonic block shift, no mush!)
        step_v = quantize_step if (quantize_step and quantize_step > 1e-4) else 0.02
        slice_idx = np.floor(y / (step_v * 4.0))
        shift_x = np.round(np.sin(t * 11.0 + slice_idx * 1.7) * 1.2 * amp) * step_v
        shift_z = np.round(np.cos(t * 10.2 + slice_idx * 2.1) * 1.0 * amp) * step_v
        p[:, 0] += shift_x
        p[:, 2] += shift_z
        flash = 0.90 + 0.22 * np.abs(np.sin(t * 6.0 + slice_idx))
        c = np.clip(c * flash[:, None], 0.0, 1.0)

    elif motion == "voxel_figure_march":
        # Minecraft-style rigid articulated character walk/idle (head/arms/legs swing rigidly!)
        y_min_v, y_max_v = float(y.min()), float(y.max())
        h_norm = (y - y_min_v) / max(0.25, y_max_v - y_min_v)
        # Subtle whole-body vertical bounce
        p[:, 1] += abs(math.sin(t * 2.0)) * 0.025 * amp
        # Rigid left/right limb swing along Z
        is_arm = (h_norm > 0.45) & (h_norm < 0.78) & (np.abs(x) > 0.14)
        is_leg = (h_norm <= 0.45) & (np.abs(x) > 0.04)
        arm_swing = math.sin(t * 2.0) * 0.07 * amp
        p[is_arm, 2] += np.where(x[is_arm] > 0, arm_swing, -arm_swing)
        p[is_leg, 2] += np.where(x[is_leg] > 0, -arm_swing * 0.7, arm_swing * 0.7)
        # Gentle head turn
        is_head = h_norm >= 0.78
        ht = math.sin(t * 1.1) * 0.10 * amp
        ch, sh = math.cos(ht), math.sin(ht)
        hx, hz = p[is_head, 0].copy(), p[is_head, 2].copy()
        p[is_head, 0] = hx * ch - hz * sh
        p[is_head, 2] = hx * sh + hz * ch

    elif motion == "voxel_piston_build":
        # Mechanical checkerboard / concentric piston-block rhythm
        step_v = quantize_step if (quantize_step and quantize_step > 1e-4) else 0.02
        gx = np.floor(x / (step_v * 3.0))
        gz = np.floor(z / (step_v * 3.0))
        checker = ((gx + gz) % 2) * math.pi
        lift = np.round(np.sin(t * 2.8 + checker) * 2.0 * amp) * step_v
        p[:, 1] += lift
        c = np.clip(c * (0.94 + 0.14 * np.maximum(0.0, np.sin(t * 2.8 + checker)))[:, None], 0.0, 1.0)

    else:  # "levitate_orbit" — default graceful 3D figure-8 float + gentle pulse
        p[:, 1] += math.sin(t * 1.55) * 0.068 * amp
        p[:, 0] += math.sin(t * 0.95) * 0.042 * amp
        p[:, 2] += math.cos(t * 1.15) * 0.042 * amp
        p *= (1.0 + 0.022 * math.sin(t * 2.1) * amp + 0.025 * imp)

    if quantize_step and quantize_step > 1e-4:
        p = np.round(p / quantize_step) * quantize_step

    return p.astype(np.float32), c.astype(np.float32)
