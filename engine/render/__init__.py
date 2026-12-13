"""Vibe Engine v7.0 Unified 3D/2D Render Package (strict lazy GPU imports)."""

__all__ = [
    "IRenderBackend",
    "create_render_backend",
]


def __getattr__(name: str):
    if name in ("IRenderBackend", "create_render_backend"):
        from . import backend
        return getattr(backend, name)
    raise AttributeError(name)
