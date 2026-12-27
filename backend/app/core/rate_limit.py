"""Limiteur de débit en mémoire (fenêtre glissante), contre le brute-force sur /auth.

Render gratuit = une seule instance : un limiteur en mémoire suffit. Avec plusieurs
instances, il faudrait un stockage partagé (Redis) — voir ADR-003.
"""

import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import Request

from app.core.config import get_settings
from app.core.errors import TooManyRequestsError


class SlidingWindowLimiter:
    def __init__(
        self, max_calls: int, window_seconds: float, clock: Callable[[], float] = time.monotonic
    ):
        self.max_calls = max_calls
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str) -> float:
        """Enregistre un appel. Retourne 0 si autorisé, sinon le nombre de secondes à attendre."""
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.max_calls:
                return self.window - (now - hits[0])
            hits.append(now)
            return 0.0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_settings = get_settings()
auth_limiter = SlidingWindowLimiter(
    max_calls=_settings.auth_rate_limit, window_seconds=_settings.auth_rate_window_seconds
)


def client_ip(request: Request) -> str:
    # Derrière le proxy Render, uvicorn --proxy-headers renseigne request.client
    return request.client.host if request.client else "unknown"


def limit_auth(request: Request) -> None:
    retry_after = auth_limiter.hit(f"{client_ip(request)}:{request.url.path}")
    if retry_after:
        seconds = max(1, int(retry_after) + 1)
        raise TooManyRequestsError(
            f"Trop de tentatives. Réessayez dans {seconds} secondes.",
            code="RATE_LIMITED",
            headers={"Retry-After": str(seconds)},
        )
