# Spec Delta: 07-audio-beat-sequencer

## ADDED Requirements

### Requirement: 3D Spatial Audio, BeatClock, and Deterministic MP4 Capture
The audio and video subsystems SHALL provide 4-bus mixing with distance attenuation and constant-power stereo panning, `BeatClock` beat event broadcasting, `TimelineSequencer` camera/voxel transition playback, and FFmpeg MP4 capture for offline rendering and `F9` live recording.

#### Scenario: Deterministic offline MP4 rendering
- **WHEN** a timeline is rendered for 48 frames at 24 fps
- **THEN** the generated MP4 matches the requested resolution, frame rate, and 2.0-second duration within `0.05s`.
