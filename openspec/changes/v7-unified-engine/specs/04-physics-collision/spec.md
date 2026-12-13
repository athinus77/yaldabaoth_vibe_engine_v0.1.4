# Spec Delta: 04-physics-collision

## ADDED Requirements

### Requirement: 3D/2D Physics, VoxelChunkCollider, Triggers, and Particles
The physics subsystem SHALL provide `LitePhysicsBackend` (zero C++ build dependencies) and optional `PyBulletBackend`, supporting rigid bodies, `VoxelChunkCollider`, trigger events (`on_trigger_enter`/`stay`/`exit`), raycast/screen picking, and physical particles.

#### Scenario: Player blocked by voxel altar and entering trigger volume
- **WHEN** a character moves toward a voxel altar preceded by a trigger box
- **THEN** `on_trigger_enter` fires on `EventBus` and `VoxelChunkCollider` prevents penetration into solid voxels.
