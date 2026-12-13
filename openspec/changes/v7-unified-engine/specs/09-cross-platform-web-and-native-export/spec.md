# Spec Delta: 09-cross-platform-web-and-native-export

## ADDED Requirements

### Requirement: Zero-GPU Single-File WebGL2 HTML5 and Native Release Export
The `engine.exporter` module SHALL operate with zero GPU library imports, compress `.vgame.json` voxel/point-cloud geometry into self-contained single-file WebGL2 HTML5 games (`< 3 MB`, zero external CDN links, 5 controllers, AABB collision, raycast picking), and generate Windows/Linux native build bundles and GitHub Actions workflows.

#### Scenario: Exporting playable HTML5 and cross-platform bundles in a GPU-less sandbox
- **WHEN** `engine.cli export` runs with `--target web` and `--target all` while GPU libraries are blocked
- **THEN** the exported HTML5 passes `node --check` with zero syntax errors and the native bundle includes `build_windows.ps1`, `build_linux.sh`, and `.github/workflows/build_release.yml`.
