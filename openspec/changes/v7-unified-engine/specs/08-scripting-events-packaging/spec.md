# Spec Delta: 08-scripting-events-packaging

## ADDED Requirements

### Requirement: Behavior Scripting, FSM, Checksummed Saves, Inspector, and CLI
The engine SHALL provide `Behavior` lifecycle hooks, `StateMachine`, SHA-256 checksummed `SaveManager` slots, toggleable `F12` `DevInspector` (with `F8` collider wireframes), and a unified `engine.cli` entrypoint (`play`, `render`, `import-v6`, `build-exe`, `export`).

#### Scenario: Save file integrity verification and CLI import
- **WHEN** a saved slot is modified externally and reloaded, or a v6.3 script is imported via `engine.cli import-v6`
- **THEN** tampered saves raise a checksum validation error and imported scripts serialize cleanly to `.vscene.json`.
