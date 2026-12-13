"""Phase 6 tests: 3D Spatial Audio, BeatClock, VideoCapturePipeline MP4 & ffprobe verification."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from demos.demo_04_sacred_temple_playable_and_video import run_demo_04
from engine.audio import AudioEngine, BeatClock, compute_spatial_gain_pan
from engine.core import AudioListenerComponent, AudioSource3DComponent, EventBus, Transform3D, World
from engine.video import find_ffmpeg_executable, render_timeline_to_mp4


def test_3d_spatial_audio_attenuation_and_cosine_panning():
    # Source directly on listener's right (+X): pan = +1 -> left=0, right=atten
    g_r, l_r, r_r = compute_spatial_gain_pan((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (4.0, 0.0, 0.0), min_dist=1.0, max_dist=10.0)
    assert g_r > 0.0
    assert abs(l_r) < 1e-5
    assert abs(r_r - g_r) < 1e-4

    # Source directly on listener's left (-X): pan = -1 -> left=atten, right=0
    g_l, l_l, r_l = compute_spatial_gain_pan((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (-4.0, 0.0, 0.0), min_dist=1.0, max_dist=10.0)
    assert abs(r_l) < 1e-5
    assert abs(l_l - g_l) < 1e-4

    # Source in front (+Z / -Z): equal left & right (0.707 * gain)
    g_f, l_f, r_f = compute_spatial_gain_pan((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, -4.0), min_dist=1.0, max_dist=10.0)
    assert abs(l_f - r_f) < 1e-5
    assert abs(l_f - g_f * math.sqrt(0.5)) < 1e-4

    # AudioEngine ECS update & 4 bus volumes
    world = World()
    eng = AudioEngine(enable_hardware=False)
    eng.set_bus_volume("Master", 0.8)
    eng.set_bus_volume("SFX", 0.5)
    lis = world.create_entity(name="Listener")
    world.add_component(lis, Transform3D(position=(0.0, 0.0, 0.0)))
    world.add_component(lis, AudioListenerComponent())
    src = world.create_entity(name="Fire")
    world.add_component(src, Transform3D(position=(3.0, 0.0, 0.0)))
    world.add_component(src, AudioSource3DComponent(bus="SFX", volume=1.0))
    eng.update(world)
    gain, lg, rg = eng.source_mix_state[src]
    assert rg > lg and gain > 0.0


def test_beat_clock_events():
    bus = EventBus()
    beats = []
    bus.subscribe("on_beat", lambda e: beats.append(e["beat_idx"]))
    bc = BeatClock(bpm=120.0, fps=24)
    for f in range(48):
        bc.update(f / 24.0, event_bus=bus)
    assert beats == [0, 1, 2, 3]


def test_offline_video_render_48_frames_mp4(tmp_path: Path):
    mp4_out = tmp_path / "v7_48frames.mp4"
    render_timeline_to_mp4(
        timeline_path=ROOT / "data" / "scene_assembly_demo.json",
        output_path=mp4_out,
        style_id="epic_sacred_cosmos",
        backend_mode="gpu",
        max_frames=48,
    )
    assert mp4_out.exists() and mp4_out.stat().st_size > 5000

    # Verify resolution, fps, and 2.0s duration using ffprobe if available, or PyAV (av)
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,duration", "-of", "json", str(mp4_out)],
            capture_output=True, text=True, check=True,
        )
        info = json.loads(proc.stdout)["streams"][0]
        assert int(info["width"]) == 1280 and int(info["height"]) == 720
        assert abs(float(info["duration"]) - 2.0) < 0.05
    else:
        import av
        with av.open(str(mp4_out)) as container:
            vstream = container.streams.video[0]
            assert vstream.width == 1280 and vstream.height == 720
            dur = float(vstream.duration * vstream.time_base)
            assert abs(dur - 2.0) < 0.05


def test_demo_04_dual_mode_smoke(tmp_path: Path):
    mp4 = tmp_path / "temple.mp4"
    res = run_demo_04(mode="video", backend_mode="software", frames=12, output_mp4=mp4, headless=True)
    assert res["lit"] is True
    assert mp4.exists() and mp4.stat().st_size > 2000
