"""GLFW Window & ModernGL Headless Context Manager (strict lazy GPU imports)."""
from __future__ import annotations

from typing import Any, Optional, Tuple


class RenderContext:
    """Manages either an offscreen standalone ModernGL context or a live GLFW window."""

    def __init__(
        self,
        width: int = 1280,
        height: int = 720,
        headless: bool = True,
        title: str = "Vibe Engine v7.0",
        vsync: bool = True,
    ) -> None:
        import moderngl  # lazy import

        self.width = int(width)
        self.height = int(height)
        self.headless = bool(headless)
        self.title = title
        self.window: Any = None
        self._glfw: Any = None

        if self.headless:
            self.ctx = moderngl.create_standalone_context(require=330)
            self.fbo = self.ctx.simple_framebuffer((self.width, self.height), components=4)
            self.fbo.use()
        else:
            import glfw  # lazy import

            if not glfw.init():
                raise RuntimeError("Failed to initialize GLFW")
            self._glfw = glfw
            glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
            glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
            glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
            glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
            glfw.window_hint(glfw.SAMPLES, 4)

            win = glfw.create_window(self.width, self.height, self.title, None, None)
            if not win:
                glfw.terminate()
                raise RuntimeError("Failed to create GLFW OpenGL 3.3 window")
            self.window = win
            glfw.make_context_current(win)
            glfw.swap_interval(1 if vsync else 0)
            self.ctx = moderngl.create_context()
            self.fbo = self.ctx.simple_framebuffer((self.width, self.height), components=4)

    def resize(self, width: int, height: int) -> None:
        w, h = max(1, int(width)), max(1, int(height))
        if w == self.width and h == self.height:
            return
        self.width, self.height = w, h
        if self.fbo is not None:
            self.fbo.release()
        self.fbo = self.ctx.simple_framebuffer((w, h), components=4)

    def get_framebuffer_size(self) -> Tuple[int, int]:
        if self.window is not None and self._glfw is not None:
            w, h = self._glfw.get_framebuffer_size(self.window)
            return max(1, int(w)), max(1, int(h))
        return self.width, self.height

    def should_close(self) -> bool:
        if self.window is not None and self._glfw is not None:
            return bool(self._glfw.window_should_close(self.window))
        return False

    def poll_events(self) -> None:
        if self._glfw is not None:
            self._glfw.poll_events()

    def swap_buffers(self) -> None:
        if self.window is not None and self._glfw is not None:
            self._glfw.swap_buffers(self.window)

    def release(self) -> None:
        if self.fbo is not None:
            try:
                self.fbo.release()
            except Exception:
                pass
            self.fbo = None
        if self.ctx is not None:
            try:
                self.ctx.release()
            except Exception:
                pass
            self.ctx = None
        if self.window is not None and self._glfw is not None:
            try:
                self._glfw.destroy_window(self.window)
                self._glfw.terminate()
            except Exception:
                pass
            self.window = None
