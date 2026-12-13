# Spec Delta: 01-ecs-scene-graph

## ADDED Requirements

### Requirement: ECS World and Hierarchy Scene Graph
The engine SHALL provide an Entity-Component-System `World` with archetype-indexed queries, deferred end-of-frame entity destruction, hierarchical `Transform3D`/`Transform2D` world matrix propagation, `.vscene.json` persistence, and zero-loss loading of all 85 v6.3 `.npz` assets.

#### Scenario: Hierarchical transform propagation and v6.3 asset spawn
- **WHEN** a parent entity rotates `90°` around Y and translates while a v6.3 voxel asset is spawned via `V6AssetAdapter`
- **THEN** the child entity `world_matrix` reflects inherited rotation and translation, and the spawned voxel entity builds a watertight surface with zero isolated voxels.
