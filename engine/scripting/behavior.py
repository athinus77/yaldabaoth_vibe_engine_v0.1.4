"""Behavior Scripts, Finite State Machine (FSM), and Checksummed JSON SaveManager."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from engine.core.ecs import Component, EntityId, System, World, register_component
from engine.paths import SAVES_DIR


class Behavior:
    """Unity/Godot-style lifecycle script attached to an entity."""

    def __init__(self) -> None:
        self.world: Optional[World] = None
        self.entity_id: Optional[EntityId] = None
        self._started: bool = False

    def on_start(self, world: World, entity_id: EntityId) -> None:
        pass

    def on_update(self, dt: float) -> None:
        pass

    def on_fixed_update(self, fixed_dt: float) -> None:
        pass

    def on_beat(self, beat_idx: int, impact: float) -> None:
        pass

    def on_destroy(self) -> None:
        pass


@register_component
@dataclass
class BehaviorComponent(Component):
    """Holds one or more Behavior instances attached to an entity."""
    behaviors: List[Behavior] = field(default_factory=list, repr=False)
    script_names: List[str] = field(default_factory=list)

    def add(self, behavior: Behavior) -> None:
        self.behaviors.append(behavior)
        name = type(behavior).__name__
        if name not in self.script_names:
            self.script_names.append(name)

    def to_dict(self) -> Dict[str, Any]:
        return {"script_names": list(self.script_names)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BehaviorComponent":
        return cls(script_names=list(data.get("script_names", [])))


class BehaviorSystem(System):
    """Drives Behavior lifecycle hooks across the ECS World."""

    def on_update(self, world: World, dt: float) -> None:
        for eid, (bc,) in world.query(BehaviorComponent):
            for beh in bc.behaviors:
                if not beh._started:
                    beh.world = world
                    beh.entity_id = eid
                    beh.on_start(world, eid)
                    beh._started = True
                beh.on_update(dt)

    def on_fixed_update(self, world: World, fixed_dt: float) -> None:
        for eid, (bc,) in world.query(BehaviorComponent):
            for beh in bc.behaviors:
                if not beh._started:
                    beh.world = world
                    beh.entity_id = eid
                    beh.on_start(world, eid)
                    beh._started = True
                beh.on_fixed_update(fixed_dt)

    def dispatch_beat(self, world: World, beat_idx: int, impact: float) -> None:
        for _, (bc,) in world.query(BehaviorComponent):
            for beh in bc.behaviors:
                beh.on_beat(beat_idx, impact)


class StateMachine:
    """Generic Finite State Machine (e.g. MENU -> PLAYING -> PAUSED -> CUTSCENE -> GAME_OVER)."""

    def __init__(self, initial_state: str) -> None:
        self.current_state: str = initial_state
        self._on_enter: Dict[str, Callable[[], Any]] = {}
        self._on_exit: Dict[str, Callable[[], Any]] = {}
        self._on_update: Dict[str, Callable[[float], Any]] = {}
        self._transitions: Dict[Tuple[str, str], str] = {}

    def add_state(
        self,
        name: str,
        on_enter: Optional[Callable[[], Any]] = None,
        on_exit: Optional[Callable[[], Any]] = None,
        on_update: Optional[Callable[[float], Any]] = None,
    ) -> None:
        if on_enter:
            self._on_enter[name] = on_enter
        if on_exit:
            self._on_exit[name] = on_exit
        if on_update:
            self._on_update[name] = on_update

    def add_transition(self, src_state: str, event_name: str, dst_state: str) -> None:
        self._transitions[(src_state, event_name)] = dst_state

    def trigger(self, event_name: str) -> bool:
        key = (self.current_state, event_name)
        if key not in self._transitions:
            return False
        nxt = self._transitions[key]
        self.transition_to(nxt)
        return True

    def transition_to(self, next_state: str) -> None:
        if next_state == self.current_state:
            return
        if self.current_state in self._on_exit:
            self._on_exit[self.current_state]()
        self.current_state = next_state
        if next_state in self._on_enter:
            self._on_enter[next_state]()

    def update(self, dt: float) -> None:
        fn = self._on_update.get(self.current_state)
        if fn:
            fn(dt)


class SaveManager:
    """Versioned, SHA-256 checksum-verified JSON save/load system."""

    SCHEMA_VERSION = "7.0"

    def __init__(self, saves_dir: Optional[Path | str] = None) -> None:
        self.saves_dir = Path(saves_dir) if saves_dir else SAVES_DIR
        self.saves_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _compute_checksum(payload: Dict[str, Any]) -> str:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def save_slot(self, slot_name: str, state: Dict[str, Any]) -> Path:
        body = {
            "schema_version": self.SCHEMA_VERSION,
            "slot": slot_name,
            "data": state,
        }
        envelope = {
            **body,
            "checksum": self._compute_checksum(body),
        }
        out = self.saves_dir / f"{slot_name}.json"
        out.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return out

    def load_slot(self, slot_name: str) -> Dict[str, Any]:
        src = self.saves_dir / f"{slot_name}.json"
        if not src.exists():
            raise FileNotFoundError(f"Save slot not found: {src}")
        envelope = json.loads(src.read_text(encoding="utf-8"))
        saved_sum = envelope.get("checksum", "")
        body = {
            "schema_version": envelope.get("schema_version"),
            "slot": envelope.get("slot"),
            "data": envelope.get("data"),
        }
        expected = self._compute_checksum(body)
        if saved_sum != expected:
            raise ValueError(f"Save slot {slot_name!r} failed checksum verification (corrupted or tampered).")
        return dict(envelope["data"])
