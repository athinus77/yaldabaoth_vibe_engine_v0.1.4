# Spec Delta: 02-rendering-3d-2d

## ADDED Requirements

### Requirement: Dual GPU and Software Render Backends
The rendering layer SHALL expose `IRenderBackend` with lazy GPU imports (`ModernGLBackend`) and automatic zero-GPU CPU fallback (`PyCairoSoftwareBackend`) supporting instanced HD voxels, feathered point clouds, PBR meshes, 2D sprites, and `wargame_map` boards.

#### Scenario: Automatic software fallback without moderngl
- **WHEN** `--backend auto` runs in an environment where `moderngl` and `glfw` cannot be imported
- **THEN** the engine seamlessly selects `PyCairoSoftwareBackend` without `ImportError` and renders valid non-black frames.
