"""Small per-process rate limit for public authentication attempts."""

from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status

ATTEMPT_LIMIT = 10
WINDOW_SECONDS = 60
MAX_CLIENTS = 10_000
_attempts: dict[str, deque[float]] = {}
_lock = Lock()
_request_count = 0


def enforce_auth_rate_limit(request: Request) -> None:
    """Limit one client to ten authentication attempts per minute."""

    global _request_count
    client = request.client
    client_key = client.host if client else "unknown"
    now = monotonic()
    cutoff = now - WINDOW_SECONDS

    with _lock:
        _request_count += 1
        if client_key not in _attempts and len(_attempts) >= MAX_CLIENTS:
            _attempts.pop(next(iter(_attempts)))
        attempts = _attempts.setdefault(client_key, deque())
        while attempts and attempts[0] <= cutoff:
            attempts.popleft()
        if len(attempts) >= ATTEMPT_LIMIT:
            retry_after = max(1, ceil(WINDOW_SECONDS - (now - attempts[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Try again shortly.",
                headers={"Retry-After": str(retry_after)},
            )
        attempts.append(now)

        if _request_count % 128 == 0:
            for address, timestamps in list(_attempts.items()):
                while timestamps and timestamps[0] <= cutoff:
                    timestamps.popleft()
                if not timestamps:
                    _attempts.pop(address, None)
