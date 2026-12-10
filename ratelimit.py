"""Prosty limiter w pamięci (per IP) - bez zewnętrznych zależności.
Chroni przed spamem: za dużo zapytań z jednego IP -> odmowa (bez wołania modelu).
Osobno dławi liczbę maili, żeby skrzynka się nie zalała.
Działa dla pojedynczego kontenera backendu (stan w RAM-ie)."""

import time
from collections import deque, defaultdict

_hits = defaultdict(deque)      # ip -> kolejka timestampów zapytań
_emails = deque()              # timestampy wysłanych powiadomień (globalnie)


def allow(ip: str, per_min: int, per_hour: int) -> bool:
    """Czy wpuścić zapytanie z tego IP (sliding window 1 min / 1 godz)."""
    now = time.time()
    dq = _hits[ip]
    while dq and now - dq[0] > 3600:
        dq.popleft()
    in_hour = len(dq)
    in_min = sum(1 for t in dq if now - t <= 60)
    if in_min >= per_min or in_hour >= per_hour:
        return False
    dq.append(now)
    return True


def allow_email(per_hour: int) -> bool:
    """Czy wysłać kolejne powiadomienie mailowe (globalny limit na godzinę)."""
    now = time.time()
    while _emails and now - _emails[0] > 3600:
        _emails.popleft()
    if len(_emails) >= per_hour:
        return False
    _emails.append(now)
    return True
