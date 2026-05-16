"""kalshi-py-client: minimal read-only Python client for Kalshi REST + WebSocket.

Public market data only — no auth required. For trading endpoints, use the
official kalshi-python SDK.
"""

from kalshi.rest.client import KalshiClient
from kalshi.ws.client import KalshiWebSocket

__version__ = "0.1.0"
__all__ = ["KalshiClient", "KalshiWebSocket"]
