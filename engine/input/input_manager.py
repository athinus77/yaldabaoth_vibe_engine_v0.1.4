"""Action-mapped InputManager with UI blocking, cursor locking, and GLFW/Gamepad support."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from engine.paths import CONFIG_DIR

CURSOR_NORMAL = "CURSOR_NORMAL"
CURSOR_LOCKED = "CURSOR_LOCKED"

DEFAULT_BINDINGS: Dict[str, List[str]] = {
    "move_forward": ["W", "UP"],
    "move_backward": ["S", "DOWN"],
    "move_left": ["A", "LEFT"],
    "move_right": ["D", "RIGHT"],
    "jump": ["SPACE"],
    "sprint": ["LEFT_SHIFT", "RIGHT_SHIFT"],
    "interact": ["E"],
    "rotate_left": ["Q"],
    "rotate_right": ["E"],
    "record_keyframe": ["K"],
    "toggle_pause": ["ESCAPE"],
    "toggle_mode": ["F5"],
    "quick_save": ["F6"],
    "quick_load": ["F7"],
    "toggle_colliders": ["F8"],
    "record_video": ["F9"],
    "toggle_inspector": ["F12"],
    "style_1": ["1"],
    "style_2": ["2"],
    "style_3": ["3"],
    "style_4": ["4"],
    "style_5": ["5"],
    "ctrl_1": ["F1"],
    "ctrl_2": ["F2"],
    "ctrl_3": ["F3"],
    "ctrl_4": ["F4"],
}


def _glfw_key_name(glfw_mod: Any, key: int) -> str:
    special = {
        glfw_mod.KEY_W: "W",
        glfw_mod.KEY_A: "A",
        glfw_mod.KEY_S: "S",
        glfw_mod.KEY_D: "D",
        glfw_mod.KEY_E: "E",
        glfw_mod.KEY_Q: "Q",
        glfw_mod.KEY_K: "K",
        glfw_mod.KEY_UP: "UP",
        glfw_mod.KEY_DOWN: "DOWN",
        glfw_mod.KEY_LEFT: "LEFT",
        glfw_mod.KEY_RIGHT: "RIGHT",
        glfw_mod.KEY_SPACE: "SPACE",
        glfw_mod.KEY_LEFT_SHIFT: "LEFT_SHIFT",
        glfw_mod.KEY_RIGHT_SHIFT: "RIGHT_SHIFT",
        glfw_mod.KEY_ESCAPE: "ESCAPE",
        glfw_mod.KEY_ENTER: "ENTER",
        glfw_mod.KEY_BACKSPACE: "BACKSPACE",
        glfw_mod.KEY_TAB: "TAB",
        glfw_mod.KEY_1: "1",
        glfw_mod.KEY_2: "2",
        glfw_mod.KEY_3: "3",
        glfw_mod.KEY_4: "4",
        glfw_mod.KEY_5: "5",
        glfw_mod.KEY_F1: "F1",
        glfw_mod.KEY_F2: "F2",
        glfw_mod.KEY_F3: "F3",
        glfw_mod.KEY_F4: "F4",
        glfw_mod.KEY_F5: "F5",
        glfw_mod.KEY_F6: "F6",
        glfw_mod.KEY_F7: "F7",
        glfw_mod.KEY_F8: "F8",
        glfw_mod.KEY_F9: "F9",
        glfw_mod.KEY_F12: "F12",
    }
    return special.get(key, f"KEY_{key}")


class InputManager:
    """Unified action/axis input layer supporting keyboard, mouse, GLFW, and gamepad deadzone."""

    def __init__(self, config_path: Optional[Path | str] = None, deadzone: float = 0.15) -> None:
        self.config_path = Path(config_path) if config_path else (CONFIG_DIR / "input_map.json")
        self.deadzone = float(deadzone)
        self.bindings: Dict[str, List[str]] = {k: list(v) for k, v in DEFAULT_BINDINGS.items()}
        if self.config_path.exists():
            try:
                loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
                self.bindings.update({k: list(v) for k, v in loaded.get("actions", {}).items()})
            except Exception:
                pass

        self._keys_down: Set[str] = set()
        self._keys_prev: Set[str] = set()
        self._mouse_buttons: Set[int] = set()
        self._mouse_buttons_prev: Set[int] = set()

        self.mouse_pos: Tuple[float, float] = (0.0, 0.0)
        self._last_mouse_pos: Optional[Tuple[float, float]] = None
        self.mouse_delta: Tuple[float, float] = (0.0, 0.0)
        self.scroll_delta: Tuple[float, float] = (0.0, 0.0)
        self.text_queue: List[str] = []

        self.cursor_mode: str = CURSOR_NORMAL
        self.ui_blocking: bool = False
        self._window: Any = None
        self._glfw: Any = None
        self._gamepad_axes: Dict[int, float] = {}

    def save_bindings(self, path: Optional[Path | str] = None) -> Path:
        out = Path(path) if path else self.config_path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"actions": self.bindings}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    def rebind_action(self, action: str, keys: List[str]) -> None:
        self.bindings[action] = [k.upper() for k in keys]

    def set_cursor_mode(self, mode: str) -> None:
        self.cursor_mode = mode
        if self._window is not None and self._glfw is not None:
            gmode = self._glfw.CURSOR_DISABLED if mode == CURSOR_LOCKED else self._glfw.CURSOR_NORMAL
            self._glfw.set_input_mode(self._window, self._glfw.CURSOR, gmode)

    def set_ui_blocking(self, blocked: bool) -> None:
        self.ui_blocking = bool(blocked)
        if blocked and self.cursor_mode == CURSOR_LOCKED:
            self.set_cursor_mode(CURSOR_NORMAL)

    def attach_glfw_window(self, window: Any) -> None:
        import glfw  # lazy import

        self._window = window
        self._glfw = glfw

        def _on_key(win, key, scancode, action, mods):
            kname = _glfw_key_name(glfw, key)
            if action == glfw.PRESS:
                self._keys_down.add(kname)
                if kname == "ESCAPE" and self.cursor_mode == CURSOR_LOCKED:
                    self.set_cursor_mode(CURSOR_NORMAL)
            elif action == glfw.RELEASE:
                self._keys_down.discard(kname)

        def _on_char(win, codepoint):
            self.text_queue.append(chr(codepoint))

        def _on_cursor(win, xpos, ypos):
            self.inject_mouse_move(xpos, ypos)

        def _on_mouse_btn(win, button, action, mods):
            if action == glfw.PRESS:
                self._mouse_buttons.add(int(button))
            elif action == glfw.RELEASE:
                self._mouse_buttons.discard(int(button))

        def _on_scroll(win, xoff, yoff):
            self.scroll_delta = (self.scroll_delta[0] + float(xoff), self.scroll_delta[1] + float(yoff))

        glfw.set_key_callback(window, _on_key)
        glfw.set_char_callback(window, _on_char)
        glfw.set_cursor_pos_callback(window, _on_cursor)
        glfw.set_mouse_button_callback(window, _on_mouse_btn)
        glfw.set_scroll_callback(window, _on_scroll)

    def inject_key(self, key: str, pressed: bool) -> None:
        k = key.upper()
        if pressed:
            self._keys_down.add(k)
        else:
            self._keys_down.discard(k)

    def inject_mouse_move(self, x: float, y: float) -> None:
        pos = (float(x), float(y))
        if self._last_mouse_pos is None:
            self._last_mouse_pos = pos
        dx = pos[0] - self._last_mouse_pos[0]
        dy = pos[1] - self._last_mouse_pos[1]
        self._last_mouse_pos = pos
        self.mouse_pos = pos
        self.mouse_delta = (self.mouse_delta[0] + dx, self.mouse_delta[1] + dy)

    def inject_mouse_button(self, button: int, pressed: bool) -> None:
        if pressed:
            self._mouse_buttons.add(int(button))
        else:
            self._mouse_buttons.discard(int(button))

    def inject_scroll(self, dx: float, dy: float) -> None:
        self.scroll_delta = (self.scroll_delta[0] + float(dx), self.scroll_delta[1] + float(dy))

    def set_gamepad_axis(self, axis_idx: int, value: float) -> None:
        v = float(value)
        if abs(v) < self.deadzone:
            v = 0.0
        self._gamepad_axes[int(axis_idx)] = max(-1.0, min(1.0, v))

    def end_frame(self) -> None:
        """Snapshot pressed keys/buttons and reset frame deltas."""
        self._keys_prev = set(self._keys_down)
        self._mouse_buttons_prev = set(self._mouse_buttons)
        self.mouse_delta = (0.0, 0.0)
        self.scroll_delta = (0.0, 0.0)
        self.text_queue.clear()

    def _action_down_in(self, action: str, key_set: Set[str]) -> bool:
        keys = self.bindings.get(action, ())
        return any(k in key_set for k in keys)

    def is_action_pressed(self, action: str, ignore_ui_block: bool = False) -> bool:
        if self.ui_blocking and not ignore_ui_block:
            return False
        return self._action_down_in(action, self._keys_down)

    def is_action_just_pressed(self, action: str, ignore_ui_block: bool = False) -> bool:
        if self.ui_blocking and not ignore_ui_block:
            return False
        return self._action_down_in(action, self._keys_down) and not self._action_down_in(action, self._keys_prev)

    def is_action_just_released(self, action: str, ignore_ui_block: bool = False) -> bool:
        if self.ui_blocking and not ignore_ui_block:
            return False
        return (not self._action_down_in(action, self._keys_down)) and self._action_down_in(action, self._keys_prev)

    def is_mouse_pressed(self, button: int = 0) -> bool:
        return button in self._mouse_buttons

    def is_mouse_just_pressed(self, button: int = 0) -> bool:
        return button in self._mouse_buttons and button not in self._mouse_buttons_prev

    def get_axis(self, negative_action: str, positive_action: str) -> float:
        if self.ui_blocking:
            return 0.0
        neg = 1.0 if self.is_action_pressed(negative_action) else 0.0
        pos = 1.0 if self.is_action_pressed(positive_action) else 0.0
        return pos - neg

    def get_vector2(
        self,
        left_action: str = "move_left",
        right_action: str = "move_right",
        down_action: str = "move_backward",
        up_action: str = "move_forward",
    ) -> Tuple[float, float]:
        if self.ui_blocking:
            return (0.0, 0.0)
        x = self.get_axis(left_action, right_action)
        y = self.get_axis(down_action, up_action)
        if x == 0.0 and y == 0.0:
            x = self._gamepad_axes.get(0, 0.0)
            y = -self._gamepad_axes.get(1, 0.0)
        mag = math.hypot(x, y)
        if mag > 1.0:
            x /= mag
            y /= mag
        return (x, y)
