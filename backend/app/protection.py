"""
Two simple protections for a public demo that has no login yet:

1. Posting limits, so one visitor (or a bot) can't flood the site.
2. An admin key, so the owner can remove unwanted posts.

The counts live in memory. They reset when the server restarts, and each server
process keeps its own. That's fine for one small demo server. A bigger app
would keep them in a shared store such as Redis.
"""

import math
import secrets
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import Header, HTTPException, Request

from app.config import settings

EVERYONE = "everyone"  # a shared count for all visitors together


class RateLimiter:
    """Allows a number of requests per visitor, and in total, within a time window."""

    def __init__(self, per_visitor: int, in_total: int, window_s: int):
        self.limits = {"visitor": per_visitor, "total": in_total}
        self.window_s = window_s
        self.hits: dict[str, deque[float]] = defaultdict(deque)
        self.lock = Lock()  # requests can run at the same time, so count one at a time

    def reset(self):
        with self.lock:
            self.hits.clear()

    def seconds_to_wait(self, visitor: str) -> int:
        """Count this request and return 0, or return how long to wait if over a limit."""
        now = time.monotonic()
        with self.lock:
            # Forget everything older than the window, including visitors who left.
            for key in list(self.hits):
                times = self.hits[key]
                while times and times[0] <= now - self.window_s:
                    times.popleft()
                if not times:
                    del self.hits[key]

            keys = [(f"visitor:{visitor}", self.limits["visitor"]), (EVERYONE, self.limits["total"])]
            for key, limit in keys:
                if len(self.hits.get(key, ())) >= limit:
                    return max(1, math.ceil(self.hits[key][0] + self.window_s - now))
            for key, _ in keys:
                self.hits[key].append(now)
            return 0


def visitor_address(request: Request) -> str:
    # On a host like Render, requests arrive through a proxy, which passes the
    # visitor's address in X-Forwarded-For. A visitor can fake that header, which
    # is why RateLimiter also has a total limit that doesn't depend on it.
    if settings.behind_proxy:
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if forwarded:
            return forwarded[:64]
    return request.client.host if request.client else "unknown"


def limit_with(limiter: RateLimiter):
    """Make a FastAPI dependency that refuses requests over the limit."""

    def check(request: Request):
        wait = limiter.seconds_to_wait(visitor_address(request))
        if wait:
            minutes = math.ceil(wait / 60)
            raise HTTPException(
                status_code=429,  # "Too Many Requests"
                detail=f"That's a lot at once. Please try again in about {minutes} minute{'s' if minutes > 1 else ''}.",
                headers={"Retry-After": str(wait)},
            )

    return check


TEN_MINUTES = 10 * 60
post_limiter = RateLimiter(per_visitor=10, in_total=100, window_s=TEN_MINUTES)
import_limiter = RateLimiter(per_visitor=20, in_total=200, window_s=TEN_MINUTES)
video_limiter = RateLimiter(per_visitor=20, in_total=40, window_s=TEN_MINUTES)

limit_posts = limit_with(post_limiter)
limit_imports = limit_with(import_limiter)
limit_videos = limit_with(video_limiter)


def require_admin(x_admin_key: str = Header(default="")):
    """Only let the request through if it carries the owner's secret key."""
    if not settings.admin_key:
        raise HTTPException(status_code=403, detail="Removing posts is turned off. Set ADMIN_KEY to turn it on.")
    # compare_digest takes the same time however much of the key matches, so an
    # attacker can't guess the key piece by piece from response times.
    if not secrets.compare_digest(x_admin_key.encode(), settings.admin_key.encode()):
        raise HTTPException(status_code=403, detail="That admin key isn't right.")
