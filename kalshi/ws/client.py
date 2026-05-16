"""Kalshi WebSocket client.

Streams real-time market data: ticker quotes, executed trades, orderbook
deltas. Public channels require no auth.

Requires `websockets` package: pip install kalshi-py-client[ws]
"""

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, List, Optional

try:
    import websockets
    from websockets.client import WebSocketClientProtocol
    _HAS_WS = True
except ImportError:
    _HAS_WS = False

DEFAULT_WS_URL = "wss://api.elections.kalshi.com/trade-api/ws/v2"


class KalshiWebSocket:
    """Async WebSocket client for Kalshi's public market data streams.

    Args:
        url: Override the WS endpoint.
        ping_interval: Keep-alive ping cadence in seconds.
    """

    def __init__(self, url: str = DEFAULT_WS_URL, ping_interval: float = 20.0):
        if not _HAS_WS:
            raise ImportError(
                "kalshi WebSocket support requires the `websockets` package. "
                "Install it via: pip install kalshi-py-client[ws]"
            )
        self.url = url
        self.ping_interval = ping_interval

    @asynccontextmanager
    async def connect(self) -> AsyncIterator["Connection"]:
        """Open a WebSocket connection. Use as an async context manager."""
        ws = await websockets.connect(self.url, ping_interval=self.ping_interval)
        try:
            yield Connection(ws)
        finally:
            await ws.close()


class Connection:
    """Active WebSocket connection. Use via `await ws.connect()` context."""

    def __init__(self, ws: "WebSocketClientProtocol"):
        self._ws = ws
        self._msg_id = 0

    def _next_id(self) -> int:
        self._msg_id += 1
        return self._msg_id

    async def subscribe(self, channel: str, market_tickers: Optional[List[str]] = None) -> None:
        """Subscribe to a public channel.

        Args:
            channel: Channel name. Public channels: `ticker_v2`, `trade`,
                `orderbook_delta`, `market_lifecycle_v2`, `fill`.
            market_tickers: Optional list of specific market tickers to filter to.
        """
        params: Dict[str, Any] = {"channels": [channel]}
        if market_tickers:
            params["market_tickers"] = market_tickers
        await self._ws.send(json.dumps({
            "id": self._next_id(),
            "cmd": "subscribe",
            "params": params,
        }))

    async def unsubscribe(self, channel: str) -> None:
        """Unsubscribe from a channel."""
        await self._ws.send(json.dumps({
            "id": self._next_id(),
            "cmd": "unsubscribe",
            "params": {"channels": [channel]},
        }))

    async def messages(self) -> AsyncIterator[Dict[str, Any]]:
        """Async iterator over inbound messages.

        Each yielded dict has at minimum a `type` field. For market data,
        useful types are:
          - `ticker_v2` — price quote update
          - `trade` — executed trade
          - `orderbook_delta` — order book change
          - `subscribed` / `error` — control messages
        """
        async for raw in self._ws:
            try:
                yield json.loads(raw)
            except json.JSONDecodeError:
                # Skip malformed frames rather than crash the stream
                continue
