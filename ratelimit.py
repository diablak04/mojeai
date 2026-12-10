"""Prosty limiter w pamięci (per IP) - bez zewnętrznych zależności.
Chroni przed spamem: za dużo zapytań z jednego IP -> odmowa (bez wołania modelu).
Działa dla pojedynczego kontenera backendu (stan w RAM-ie)."""

import time
from collections import deque, defaultdict

_hits = defaultdict(deque)   # ip -> kolejka timestampów zapytań


def allow(ip: str, limit: int, window: int) -> bool:
    """Czy wpuścić zapytanie z tego IP: max `limit` zapytań w oknie `window` sekund."""
    now = time.time()
    dq = _hits[ip]
    while dq and now - dq[0] > window:
        dq.popleft()
    if len(dq) >= limit:
        return False
    dq.append(now)
    return True
