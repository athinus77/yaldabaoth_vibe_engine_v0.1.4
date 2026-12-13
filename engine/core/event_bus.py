"""Publish/Subscribe EventBus with immediate and deferred emission."""
from __future__ import annotations

from collections import deque
from typing import Any, Callable, Deque, Dict, List, Tuple


class EventBus:
    """Decoupled topic-based event bus shared across physics, UI, audio, and scripts."""

    def __init__(self) -> None:
        self._next_token: int = 1
        self._listeners: Dict[str, List[Tuple[int, Callable[..., Any]]]] = {}
        self._deferred: Deque[Tuple[str, Dict[str, Any]]] = deque()

    def subscribe(self, topic: str, callback: Callable[..., Any]) -> int:
        token = self._next_token
        self._next_token += 1
        self._listeners.setdefault(topic, []).append((token, callback))
        return token

    def unsubscribe(self, topic: str, token_or_cb: int | Callable[..., Any]) -> None:
        lst = self._listeners.get(topic)
        if not lst:
            return
        if isinstance(token_or_cb, int):
            self._listeners[topic] = [(t, cb) for t, cb in lst if t != token_or_cb]
        else:
            self._listeners[topic] = [(t, cb) for t, cb in lst if cb is not token_or_cb]

    def emit(self, topic: str, payload: Dict[str, Any] | None = None, **kwargs: Any) -> int:
        data: Dict[str, Any] = {}
        if payload:
            data.update(payload)
        if kwargs:
            data.update(kwargs)
        listeners = list(self._listeners.get(topic, ()))
        for _, cb in listeners:
            cb(data)
        return len(listeners)

    def emit_deferred(self, topic: str, payload: Dict[str, Any] | None = None, **kwargs: Any) -> None:
        data: Dict[str, Any] = {}
        if payload:
            data.update(payload)
        if kwargs:
            data.update(kwargs)
        self._deferred.append((topic, data))

    def flush(self, max_events: int = 1024) -> int:
        processed = 0
        while self._deferred and processed < max_events:
            topic, data = self._deferred.popleft()
            self.emit(topic, data)
            processed += 1
        return processed

    def clear(self) -> None:
        self._listeners.clear()
        self._deferred.clear()
