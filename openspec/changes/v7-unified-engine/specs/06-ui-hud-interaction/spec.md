# Spec Delta: 06-ui-hud-interaction

## ADDED Requirements

### Requirement: Retained Responsive UI Widgets and Dual-Mode HUD
The UI engine SHALL provide anchor-based responsive containers, 9 core interactive widgets (`Button`, `Toggle`, `Slider`, `ProgressBar`, `Label`, `TextInput`, `Dropdown`, `ModalDialog`/`DialogueBox`, `Tooltip`) with CJK font rendering, and both `VideoBeatHUD` and `GameHUD`.

#### Scenario: Scaling UI across viewport resolutions without overflow
- **WHEN** the UI canvas renders at `1280x720`, `1920x1080`, and `2560x1440`
- **THEN** all visible widgets scale proportionally within viewport bounds and respond accurately to mouse hit-testing.
