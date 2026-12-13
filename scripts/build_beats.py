#!/usr/bin/env python3
"""
Pure-music beat-sync timeline generator (v7.4).
1. Reads data/script.json.
2. If public/music/<bgmFile> exists and autoDetectBeats=true:
   - Uses librosa if installed;
   - Otherwise falls back to built-in zero-dependency NumPy + ffmpeg spectral-flux
     acoustic BPM & downbeat phase detector (detect_audio_beats_numpy).
3. Maps each scene's `beats` count to exact startFrame / durationInFrames and writes
   src/generated/timeline.json.
"""
import json
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "data" / "script.json"
TIMELINE_OUT = ROOT / "src" / "generated" / "timeline.json"


def detect_audio_beats_numpy(audio_path: Path, bpm_min: float = 65.0, bpm_max: float = 135.0):
    """Zero-dependency acoustic BPM & downbeat phase detector using ffmpeg + NumPy spectral flux."""
    try:
        sr = 22050
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(audio_path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"]
        )
        y = np.frombuffer(raw, dtype=np.float32)
        if len(y) < sr * 4:
            return None, None, None
        dur = len(y) / sr
        hop, win = 256, 1024
        n_frames = (len(y) - win) // hop
        frames = np.lib.stride_tricks.as_strided(
            y, shape=(n_frames, win), strides=(y.strides[0] * hop, y.strides[0])
        )
        window = np.hanning(win).astype(np.float32)
        spec = np.abs(np.fft.rfft(frames * window[None, :], axis=1))
        flux = np.maximum(0.0, np.diff(np.log1p(spec * 10.0), axis=0)).sum(axis=1)
        env_sr = sr / hop

        best_bpm, best_score = 96.0, -1.0
        for bpm in np.arange(bpm_min, bpm_max + 0.01, 0.25):
            period = env_sr * 60.0 / bpm
            s = 0.0
            for mult in (1, 2, 4):
                lag = int(round(period * mult))
                if lag < len(flux):
                    s += float(np.dot(flux[:-lag], flux[lag:])) / (len(flux) - lag)
            if s > best_score:
                best_score, best_bpm = s, float(bpm)

        spb = 60.0 / best_bpm
        best_off, best_off_score = 0.0, -1.0
        for off in np.linspace(0.0, spb, 120, endpoint=False):
            grid = np.arange(off, max(off + spb, dur - 1.0), spb)
            idx = np.clip((grid * env_sr).astype(int), 0, len(flux) - 1)
            sc = float(flux[idx].mean())
            if sc > best_off_score:
                best_off_score, best_off = sc, float(off)

        beat_times = np.arange(best_off, dur + spb, spb).tolist()
        print(f"[info] NumPy acoustic beat-detect: BPM={best_bpm:.2f}, offset={best_off:.4f}s, beats={len(beat_times)}")
        return round(best_bpm, 2), round(best_off, 4), beat_times
    except Exception as exc:
        print(f"[warn] NumPy acoustic beat-detect failed ({exc}) -> using script.json BPM grid.")
        return None, None, None


def detect_audio_beats(audio_path: Path):
    try:
        import librosa  # type: ignore
    except ImportError:
        bpm, _off, times = detect_audio_beats_numpy(audio_path)
        return bpm, times

    print(f"[info] Analyzing beats from {audio_path.name} with librosa...")
    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()
    print(f"[info] Detected BPM={bpm:.2f}, beats={len(beat_times)}")
    return bpm, beat_times


def main() -> None:
    data = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))
    meta = data.get("meta", {})
    fps = int(meta.get("fps", 30))
    bpm = float(meta.get("bpm", 120.0))
    offset_sec = float(meta.get("offsetSec", 0.0))
    bgm_rel = meta.get("bgmFile", "music/bgm.mp3")
    bgm_abs = ROOT / "public" / bgm_rel
    has_bgm = bgm_abs.exists()

    detected_times = None
    if has_bgm and meta.get("autoDetectBeats", True):
        det_bpm, det_times = detect_audio_beats(bgm_abs)
        if det_bpm and det_times and len(det_times) >= 8:
            bpm = round(det_bpm, 2)
            detected_times = det_times

    sec_per_beat = 60.0 / bpm
    scenes = data.get("scenes", [])
    total_beats = sum(int(s.get("beats", 8)) for s in scenes)

    if detected_times and len(detected_times) > total_beats:
        beat_times = detected_times[: total_beats + 1]
    else:
        beat_times = [offset_sec + i * sec_per_beat for i in range(total_beats + 1)]

    beat_frames = [int(round(t * fps)) for t in beat_times]

    out_scenes = []
    cursor_beat = 0
    for sc in scenes:
        b_count = int(sc.get("beats", 8))
        start_frame = beat_frames[cursor_beat]
        end_frame = beat_frames[cursor_beat + b_count]
        dur_frames = max(15, end_frame - start_frame)
        local_beats = [bf - start_frame for bf in beat_frames[cursor_beat : cursor_beat + b_count]]
        out_scenes.append({
            **sc,
            "startFrame": start_frame,
            "durationInFrames": dur_frames,
            "localBeatFrames": local_beats,
        })
        cursor_beat += b_count

    total_frames = beat_frames[cursor_beat]
    timeline = {
        "meta": {
            "title": meta.get("title", "Vibe Beat Video"),
            "fps": fps,
            "width": int(meta.get("width", 1920)),
            "height": int(meta.get("height", 1080)),
            "bpm": bpm,
            "bgmFile": bgm_rel if has_bgm else "",
            "hasBgm": has_bgm,
        },
        "totalFrames": total_frames,
        "beatFrames": beat_frames,
        "scenes": out_scenes,
    }

    TIMELINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    TIMELINE_OUT.write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[done] Wrote {TIMELINE_OUT} | BPM={bpm} | {total_beats} beats | {total_frames} frames ({total_frames / fps:.2f}s) | BGM={'YES' if has_bgm else 'NO (add public/music/bgm.mp3)'}")


if __name__ == "__main__":
    main()
