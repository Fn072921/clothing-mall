import time
from collections import deque
from collections.abc import Callable


class SlidingWindowLimiter:
    """Per-key in-process limiter. V1 runs a single uvicorn worker."""

    def __init__(
        self,
        limit: int,
        window_seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._hits: dict[int, deque[float]] = {}

    def allow(self, key: int) -> bool:
        now = self._clock()
        hits = self._hits.setdefault(key, deque())
        cutoff = now - self.window_seconds
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        return True


class ActiveRuns:
    """One in-flight answer per conversation in this process."""

    def __init__(self) -> None:
        self._active: set[int] = set()

    def acquire(self, conversation_id: int) -> bool:
        if conversation_id in self._active:
            return False
        self._active.add(conversation_id)
        return True

    def release(self, conversation_id: int) -> None:
        self._active.discard(conversation_id)

    def is_active(self, conversation_id: int) -> bool:
        return conversation_id in self._active
