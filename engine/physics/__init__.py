"""Vibe Engine v7.0 3D/2D Physics & Particle Package (zero-compile LiteBackend + optional PyBullet)."""
from .backend import (
    IPhysicsBackend,
    LAYER_ENEMY,
    LAYER_PLAYER,
    LAYER_PROJECTILE,
    LAYER_TERRAIN,
    LAYER_TRIGGER,
    LitePhysicsBackend,
    RaycastHit,
    create_physics_backend,
    screen_point_to_ray,
)
from .particles import ParticleEmitterComponent, ParticleSystem

__all__ = [
    "IPhysicsBackend",
    "LAYER_ENEMY",
    "LAYER_PLAYER",
    "LAYER_PROJECTILE",
    "LAYER_TERRAIN",
    "LAYER_TRIGGER",
    "LitePhysicsBackend",
    "ParticleEmitterComponent",
    "ParticleSystem",
    "RaycastHit",
    "create_physics_backend",
    "screen_point_to_ray",
]
