"""Limite de tentativas em memória (o servidor gratuito roda uma única instância)."""

import math
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException, status


def now() -> float:
    return time.monotonic()


class AttemptLimiter:
    def __init__(self, max_attempts: int, window_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()

    def attempt(self, key: str) -> None:
        """Registra a tentativa antes de verificar a senha; recusa com 429 se passou do limite."""
        current = now()
        with self._lock:
            # Descarta o que expirou, para a memória não crescer com nomes inventados.
            for old in [k for k, v in self._attempts.items() if v[-1] <= current - self.window_seconds]:
                del self._attempts[old]
            times = self._attempts.setdefault(key, deque(maxlen=self.max_attempts))
            while times and times[0] <= current - self.window_seconds:
                times.popleft()
            if len(times) < self.max_attempts:
                times.append(current)
                return
            wait = times[0] + self.window_seconds - current
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Muitas tentativas. Tente de novo em {max(1, math.ceil(wait / 60))} min",
            headers={"Retry-After": str(max(1, math.ceil(wait)))},
        )

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()


login_limiter = AttemptLimiter(max_attempts=10, window_seconds=15 * 60)
invite_limiter = AttemptLimiter(max_attempts=20, window_seconds=15 * 60)
