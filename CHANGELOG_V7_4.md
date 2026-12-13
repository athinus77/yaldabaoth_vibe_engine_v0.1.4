# Vibe Beat-Sync Engine v7.4 (Standardized AI Video Workflow & Auto-Beat Clean Edition)

## What's New in v7.4
1. **Standardized 6-Stage AI Video Production SOP (`docs/ai_video_production_workflow.md`, `GEMINI.md`, `.goosehints`)**
   - **Stage 1**: Topic intake & deep research dossier (≥ 7,000 Chinese characters).
   - **Stage 2 (Gate 1)**: Confirm pacing (animation duration, camera movement, dwell/hold seconds), visual style, target duration, legal/compliance rules, and forbidden items before writing the script.
   - **Stage 3**: Full layered beat-synced script generation grounded in the dossier and confirmed rules.
   - **Stage 4 (Gate 2)**: Before rendering, generate 16:9 video cover art + publishable video description, recommend specific usable non-AI royalty-free BGM tracks (direct tracks, never generic websites), audit candidate new engine assets for user approval, and let the user review the script and upload their chosen BGM + optional revised script (defaulting to the generated script if none is uploaded).
   - **Stage 5**: Auto-sync to uploaded BGM real acoustic beats & render final MP4.
   - **Stage 6**: Deliver final video + updated clean engine package (with exact size report) + changelog.
2. **Zero-Dependency Acoustic BPM & Phase Detector (`scripts/build_beats.py`)**
   - Added `detect_audio_beats_numpy()` (ffmpeg + NumPy spectral-flux autocorrelation & phase alignment) so `build_beats.py` automatically detects real BPM and downbeat offset on any uploaded MP3/WAV even without `librosa`.

## Clean Edition Guarantees
- Zero pre-rendered videos (`out/` excluded)
- Zero BGM audio files (`public/music/` excluded)
- Zero project-specific scripts/timelines (`data/script.json`, `src/generated/timeline.json`, `scripts/synth_judas_bgm.py`, `scripts/sync_eastern_thought_and_upgrade_scenes.py` excluded)
- Zero Python caches (`__pycache__`, `*.pyc` excluded)
