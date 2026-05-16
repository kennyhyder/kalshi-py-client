"""Kalshi REST client.

Default base: https://api.elections.kalshi.com/trade-api/v2 — the public
sports/election market endpoints. No auth required for read endpoints.
"""

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterator, List, Optional

try:
    import httpx  # type: ignore
    _HAS_HTTPX = True
except ImportError:
    _HAS_HTTPX = False


DEFAULT_BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
DEFAULT_TIMEOUT = 15.0
DEFAULT_USER_AGENT = "kalshi-py-client/0.1.0 (+https://github.com/kennyhyder/kalshi-py-client)"


class KalshiError(Exception):
    """Raised for non-2xx HTTP responses from Kalshi."""

    def __init__(self, status: int, body: str, url: str):
        super().__init__(f"Kalshi HTTP {status} on {url}: {body[:200]}")
        self.status = status
        self.body = body
        self.url = url


class KalshiClient:
    """Synchronous REST client for the Kalshi public market data endpoints.

    Args:
        base_url: Override the API root. Defaults to the public elections base.
        timeout: Per-request timeout in seconds.
        user_agent: Custom User-Agent header; identifies your client politely.
        max_retries: Number of retry attempts on 429/5xx (exponential backoff).
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.user_agent = user_agent
        self.max_retries = max_retries

    # ---- HTTP plumbing ----

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = self.base_url + path
        if params:
            cleaned = {k: v for k, v in params.items() if v is not None}
            url = url + "?" + urllib.parse.urlencode(cleaned)
        headers = {"Accept": "application/json", "User-Agent": self.user_agent}

        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                if _HAS_HTTPX:
                    response = httpx.get(url, headers=headers, timeout=self.timeout)
                    status = response.status_code
                    body = response.text
                else:
                    req = urllib.request.Request(url, headers=headers)
                    try:
                        with urllib.request.urlopen(req, timeout=self.timeout) as r:
                            status = r.status
                            body = r.read().decode("utf-8")
                    except urllib.error.HTTPError as e:
                        status = e.code
                        body = e.read().decode("utf-8", errors="replace") if e.fp else ""

                if status == 429 or 500 <= status < 600:
                    if attempt < self.max_retries:
                        time.sleep(0.5 * (2 ** attempt))
                        continue
                if not 200 <= status < 300:
                    raise KalshiError(status, body, url)

                return json.loads(body)
            except KalshiError:
                raise
            except Exception as e:
                last_err = e
                if attempt < self.max_retries:
                    time.sleep(0.5 * (2 ** attempt))
                    continue
                raise

        raise last_err if last_err else RuntimeError("unreachable")

    # ---- Series ----

    def list_series(self, category: Optional[str] = None, status: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        """List event series. Returns array; for paginated walking use the
        cursor field on the raw response."""
        data = self._get("/series", {"category": category, "status": status, "limit": limit})
        return data.get("series", [])

    # ---- Events ----

    def list_events(
        self,
        series_ticker: Optional[str] = None,
        status: str = "open",
        limit: int = 200,
        cursor: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List events. Returns the raw response with `events` + `cursor`."""
        return self._get("/events", {
            "series_ticker": series_ticker,
            "status": status,
            "limit": limit,
            "cursor": cursor,
        })

    def iter_events(self, **kwargs: Any) -> Iterator[Dict[str, Any]]:
        """Walk all paginated events end-to-end. Yields one event at a time."""
        cursor = None
        while True:
            page = self.list_events(cursor=cursor, **kwargs)
            for e in page.get("events", []):
                yield e
            cursor = page.get("cursor")
            if not cursor:
                break

    def get_event(self, event_ticker: str) -> Dict[str, Any]:
        """Single event detail by ticker."""
        return self._get(f"/events/{event_ticker}")

    # ---- Markets ----

    def list_markets(
        self,
        event_ticker: Optional[str] = None,
        limit: int = 200,
        cursor: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List markets. Returns raw response with `markets` + `cursor`."""
        return self._get("/markets", {
            "event_ticker": event_ticker,
            "limit": limit,
            "cursor": cursor,
            "status": status,
        })

    def iter_markets(self, event_ticker: str) -> Iterator[Dict[str, Any]]:
        """Walk all paginated markets for an event."""
        cursor = None
        while True:
            page = self.list_markets(event_ticker=event_ticker, cursor=cursor)
            for m in page.get("markets", []):
                yield m
            cursor = page.get("cursor")
            if not cursor:
                break

    def get_market(self, ticker: str) -> Dict[str, Any]:
        """Single market detail by ticker."""
        return self._get(f"/markets/{ticker}")

    # ---- Trades ----

    def get_trades(self, ticker: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Recent trades for a market."""
        data = self._get(f"/markets/trades", {"ticker": ticker, "limit": limit})
        return data.get("trades", [])
