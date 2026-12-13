"""Deterministic GPU/Software FBO -> FFmpeg MP4 Video Capture & Offline Renderer."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional
import numpy as np

from engine.audio.audio_engine import TimelineSequencer
from engine.compat.v6_adapter import V6AssetAdapter
from engine.paths import PUBLIC_DIR
from engine.render.backend import create_render_backend
from engine.render.material import shader_mode_for_style
from engine.render.pipeline import RenderPipeline
from engine.ui.hud import VideoBeatHUD


def find_ffmpeg_executable() -> str:
    """Locate ffmpeg on PATH or via imageio-ffmpeg fallback."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # lazy import

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


class VideoCapturePipeline:
    """Pipes raw BGRA frames into FFmpeg to encode H.264 (+ optional AAC BGM) MP4."""

    def __init__(
        self,
        output_path: str | Path,
        width: int = 1280,
        height: int = 720,
        fps: int = 24,
        bgm_path: Optional[str | Path] = None,
        crf: int = 20,
        preset: str = "veryfast",
    ) -> None:
        self.output_path = Path(output_path)
        self.width = int(width)
        self.height = int(height)
        self.fps = max(1, int(fps))
        self.bgm_path = Path(bgm_path) if bgm_path else None
        self.crf = int(crf)
        self.preset = preset
        self._proc: Optional[subprocess.Popen] = None
        self.frames_written: int = 0

    @property
    def is_recording(self) -> bool:
        return self._proc is not None

    def start(self) -> None:
        if self._proc is not None:
            return
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg = find_ffmpeg_executable()
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgra", "-s", f"{self.width}x{self.height}", "-r", str(self.fps),
            "-i", "-",
        ]
        has_bgm = self.bgm_path is not None and self.bgm_path.exists()
        if has_bgm:
            cmd.extend(["-i", str(self.bgm_path)])
        cmd.extend(["-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf), "-pix_fmt", "yuv420p"])
        if has_bgm:
            cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
        cmd.extend(["-movflags", "+faststart", str(self.output_path)])

        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        self.frames_written = 0

    def push_frame(self, bgra: np.ndarray) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise RuntimeError("VideoCapturePipeline is not started")
        frame = np.ascontiguousarray(bgra, dtype=np.uint8)
        if frame.shape != (self.height, self.width, 4):
            raise ValueError(f"Expected frame {(self.height, self.width, 4)}, got {frame.shape}")
        self._proc.stdin.write(frame.tobytes())
        self.frames_written += 1

    def stop(self) -> Path:
        if self._proc is not None:
            if self._proc.stdin is not None:
                self._proc.stdin.close()
            ret = self._proc.wait()
            self._proc = None
            if ret != 0:
                raise RuntimeError(f"FFmpeg exited with code {ret}")
        return self.output_path


def render_timeline_to_mp4(
    timeline_path: str | Path,
    output_path: str | Path,
    style_id: Optional[str] = None,
    backend_mode: str = "auto",
    max_frames: Optional[int] = None,
) -> Path:
    """Render a v6.3 timeline.json or script.json deterministically to MP4."""
    adapter = V6AssetAdapter()
    timeline = adapter.load_v6_timeline(timeline_path)
    seq = TimelineSequencer(timeline)
    meta = timeline.get("meta", {})
    w = int(meta.get("width", 1280))
    h = int(meta.get("height", 720))
    fps = int(meta.get("fps", 24))
    bgm_rel = meta.get("bgmFile", "")
    bgm_abs = (PUBLIC_DIR / bgm_rel) if bgm_rel else None

    total = seq.total_frames if max_frames is None else min(seq.total_frames, int(max_frames))
    backend = create_render_backend(backend=backend_mode, width=w, height=h, headless=True)
    pipeline = RenderPipeline(backend)
    hud = VideoBeatHUD()
    cap = VideoCapturePipeline(output_path=output_path, width=w, height=h, fps=fps, bgm_path=bgm_abs)

    cached_worlds: dict[int, tuple] = {}
    cap.start()
    try:
        import math
        from engine.core.components import CameraComponent, VoxelMeshComponent
        from engine.core.transform import Transform3D, quat_from_euler

        for f_idx in range(total):
            s_idx, sc, lf, b_idx, beat_f, impact = seq.get_scene_at_frame(f_idx)
            if s_idx not in cached_worlds:
                cached_worlds[s_idx] = adapter.import_v6_scene(sc, style_id=style_id)
            world, smeta = cached_worlds[s_idx]
            eff_style = style_id or smeta.get("style_id", "epic_sacred_cosmos")
            style_prof = adapter.get_style(eff_style)
            dur = max(1, int(sc.get("durationInFrames", 24)))
            progress = float(lf) / max(1.0, float(dur - 1))
            t_sec = float(lf) / float(fps)

            # Interpolate v6.3 camera choreography (yawFrom/To, pitchFrom/To, camDistFrom/To)
            vp = sc.get("visual_params", {})
            cam_cfg = vp.get("point_cloud") or vp.get("voxel") or {}
            if cam_cfg:
                yaw = float(cam_cfg.get("yawFrom", -18.0)) + (float(cam_cfg.get("yawTo", 18.0)) - float(cam_cfg.get("yawFrom", -18.0))) * progress
                pitch = float(cam_cfg.get("pitchFrom", 14.0)) + (float(cam_cfg.get("pitchTo", 8.0)) - float(cam_cfg.get("pitchFrom", 14.0))) * progress
                dist = float(cam_cfg.get("camDistFrom", 3.5)) + (float(cam_cfg.get("camDistTo", 2.6)) - float(cam_cfg.get("camDistFrom", 3.5))) * progress
                yr, pr = math.radians(yaw), math.radians(pitch)
                cx = dist * math.cos(pr) * math.sin(yr)
                cy = dist * math.sin(pr) + 0.35
                cz = dist * math.cos(pr) * math.cos(yr)
                for _, (ctr, _cc) in world.query(Transform3D, CameraComponent):
                    ctr.set_position(cx, cy, cz, world=world)
                    ctr.rotation = quat_from_euler(-pitch, yaw, 0.0, degrees=True)
                    ctr.mark_dirty(world)
                    break

                vox_tr_type = cam_cfg.get("voxelTransition", cam_cfg.get("transitionType", "flythrough"))
                vox_u = min(1.0, float(lf) / max(1.0, min(20.0, dur * 0.35)))
                for _, (_, vox) in world.query(Transform3D, VoxelMeshComponent):
                    vox.transition_type = str(vox_tr_type)
                    vox.transition_progress = vox_u

            ui_rgba = hud.render_to_rgba(
                w, h, sc, s_idx, len(seq.scenes), b_idx, len(sc.get("localBeatFrames", [0])), impact, style_prof
            )
            pipeline.render_world(
                world,
                style_id=eff_style,
                t_sec=t_sec,
                impact=impact,
                beat_f=beat_f,
                ui_rgba=ui_rgba,
                material_style_override=shader_mode_for_style(eff_style),
            )
            bgra = backend.end_frame_to_bgra()

            # Apply scene entry/exit transition overlay ("闪白硬切" / "平滑叠化")
            tr_name = str(sc.get("transition", ""))
            if "闪白" in tr_name and lf < 4:
                flash = (4 - lf) / 4.0 * 0.65
                bgra[:, :, :3] = np.clip(bgra[:, :, :3].astype(np.float32) + flash * 255.0, 0, 255).astype(np.uint8)
            elif "叠化" in tr_name and lf < 6:
                fade = (lf + 1) / 6.0
                bgra[:, :, :3] = (bgra[:, :, :3].astype(np.float32) * fade).astype(np.uint8)

            cap.push_frame(bgra)
    finally:
        cap.stop()
        backend.release()

    return Path(output_path)
