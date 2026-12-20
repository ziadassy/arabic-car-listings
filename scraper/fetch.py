"""Polite HTTP fetching: per-domain rate limit, UA rotation, retry with backoff."""
from __future__ import annotations

import random
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
]

RETRY_STATUS = {429, 500, 502, 503, 504}


class PoliteFetcher:
    def __init__(
        self,
        min_interval: float = 2.0,
        max_retries: int = 3,
        timeout: float = 20.0,
        user_agents=None,
        opener=None,
        sleep=time.sleep,
        clock=time.monotonic,
        rng=None,
    ):
        self.min_interval = min_interval
        self.max_retries = max_retries
        self.timeout = timeout
        self.user_agents = list(user_agents or USER_AGENTS)
        self.opener = opener or urllib.request.urlopen
        self.sleep = sleep
        self.clock = clock
        self.rng = rng or random.Random(0)
        self._last_hit: dict[str, float] = {}

    def _throttle(self, url: str) -> None:
        host = urlparse(url).netloc
        last = self._last_hit.get(host)
        now = self.clock()
        if last is not None:
            wait = self.min_interval - (now - last)
            if wait > 0:
                self.sleep(wait)
        self._last_hit[host] = self.clock()

    def fetch(self, url: str) -> str:
        self._throttle(url)
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": self.rng.choice(self.user_agents),
                    "Accept-Language": "ar,en;q=0.8",
                    "Accept": "text/html,application/xhtml+xml",
                },
            )
            try:
                with self.opener(request, timeout=self.timeout) as response:
                    charset = response.headers.get_content_charset() or "utf-8"
                    return response.read().decode(charset, "replace")
            except urllib.error.HTTPError as error:
                last_error = error
                if error.code not in RETRY_STATUS or attempt == self.max_retries:
                    raise
                self.sleep(2 ** (attempt - 1))
            except urllib.error.URLError as error:
                last_error = error
                if attempt == self.max_retries:
                    raise
                self.sleep(2 ** (attempt - 1))
        raise last_error  # pragma: no cover
