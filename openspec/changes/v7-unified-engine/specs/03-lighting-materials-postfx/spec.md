# Spec Delta: 03-lighting-materials-postfx

## ADDED Requirements

### Requirement: Real-Time Lighting, PCF Shadows, and HDR PostFX Stack
The GPU render pipeline SHALL support directional, point, spot, and hemisphere lights, a 2048x2048 PCF shadow map, 5 Style SDK presets switchable via hotkeys `1`–`5`, and an HDR PostFX stack including Bloom, volumetric sunbeams, SSAO, distance fog, and ACES tone mapping.

#### Scenario: Switching Style SDK presets in one frame
- **WHEN** the active style changes across presets `1` through `5`
- **THEN** background atmosphere, shader stylization, and PostFX filters update within the next rendered frame.
