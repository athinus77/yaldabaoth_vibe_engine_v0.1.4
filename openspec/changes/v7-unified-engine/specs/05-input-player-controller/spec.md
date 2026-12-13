# Spec Delta: 05-input-player-controller

## ADDED Requirements

### Requirement: Action-Mapped Input and Five Built-In Controllers
The input subsystem SHALL map keyboard, mouse, and gamepad actions via `config/input_map.json`, block gameplay inputs when modal UI or text fields capture focus, and provide FPS, TPS (with spring-arm occlusion), RTS Wargame, 2D Platformer/Topdown, and Director FreeCam controllers.

#### Scenario: Modal UI blocks gameplay movement and FPS E-interact
- **WHEN** a modal dialog or text input is active, gameplay movement queries return zero; when gameplay is active and `E` is pressed in FPS mode
- **THEN** the controller performs a crosshair raycast and emits `player_interact` for the targeted entity.
