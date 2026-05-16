# kalshi-py-client

> Minimal Python client for the [Kalshi](https://kalshi.com) public REST API and WebSocket feed. No auth required for the public market data endpoints — drop in and start reading prices.

[![PyPI version](https://img.shields.io/badge/pypi-v0.1.0-blue)](https://pypi.org/project/kalshi-py-client/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Built and used in production by [SportsBookISH](https://sportsbookish.com) to ingest Kalshi prices for every active sports + golf market across nine leagues.

## Install

```bash
pip install kalshi-py-client
```

## Usage

### REST — list series, events, markets

```python
from kalshi import KalshiClient

client = KalshiClient()  # public endpoints, no auth needed

# List active series (categories)
series = client.list_series(category="sports", limit=100)

# Get every open event in a series (e.g. NBA games)
events = client.list_events(series_ticker="KXNBAGAME", status="open")
for e in events:
    print(e["event_ticker"], e["title"])

# Get every market inside an event
markets = client.list_markets(event_ticker="KXNBAGAME-LALCEL")
for m in markets:
    print(f'{m["ticker"]} | yes_bid={m["yes_bid"]} yes_ask={m["yes_ask"]}')

# Fetch a single market by its ticker
market = client.get_market("KXMLBGAME-NYYBOS-NYY")
print(market["last_price"], market["volume_24h"])
```

### WebSocket — real-time price updates

```python
import asyncio
from kalshi import KalshiWebSocket

async def main():
    ws = KalshiWebSocket()
    async with ws.connect() as conn:
        # Subscribe to a single market's ticker stream
        await conn.subscribe("ticker_v2", market_tickers=["KXMLBGAME-NYYBOS-NYY"])
        async for msg in conn.messages():
            if msg["type"] == "ticker_v2":
                print(f'{msg["msg"]["market_ticker"]} → yes_bid={msg["msg"]["yes_bid"]}')

asyncio.run(main())
```

### Pagination helper

```python
# Walks paginated REST responses end-to-end
for event in client.iter_events(series_ticker="KXPGATOUR"):
    print(event["event_ticker"])
```

## Why this exists

Kalshi's official Python SDK requires API key auth even for public market data, and pulls in extra dependencies for trading endpoints most data consumers don't need. This client is **read-only by default**, **no-auth** for public endpoints, and supports both REST polling and WebSocket streaming with the same minimal surface.

Used by [SportsBookISH](https://sportsbookish.com) to ingest Kalshi prices every 5 minutes across 14 sports series.

## API

### `KalshiClient`

| Method | Description |
|---|---|
| `list_series(category=None, status=None, limit=200)` | List event series |
| `list_events(series_ticker=None, status="open", limit=200, cursor=None)` | List events (paginated) |
| `iter_events(**kwargs)` | Generator over all paginated events |
| `get_event(event_ticker)` | Single event detail |
| `list_markets(event_ticker=None, limit=200, cursor=None)` | List markets in an event |
| `iter_markets(event_ticker)` | Generator over all markets in an event |
| `get_market(ticker)` | Single market detail |
| `get_trades(ticker, limit=100)` | Recent trades for a market |

### `KalshiWebSocket`

| Method | Description |
|---|---|
| `connect()` | Async context manager returning a `Connection` |
| `Connection.subscribe(channel, market_tickers=[...])` | Subscribe to a channel |
| `Connection.unsubscribe(channel)` | Unsubscribe |
| `Connection.messages()` | Async iterator over inbound messages |

Public WebSocket channels: `ticker_v2` (price quotes), `trade` (executed trades), `orderbook_delta` (order book updates).

## Authentication (private endpoints only)

For trading endpoints (place orders, view portfolio), pass a Kalshi API key:

```python
client = KalshiClient(api_key="your_kalshi_key_id", api_secret_path="path/to/secret.pem")
positions = client.get_positions()
```

This client doesn't implement trading endpoints by design — use [kalshi-python](https://github.com/Kalshi/kalshi-starter-code-python) for that.

## Methodology + live data

Live Kalshi vs sportsbook odds comparison across nine sports: [sportsbookish.com](https://sportsbookish.com)
Free CC-BY dataset on Hugging Face: [kennyhyder/sportsbookish-daily-odds](https://huggingface.co/datasets/kennyhyder/sportsbookish-daily-odds)
Math utilities (no-vig, Kelly, edge): [sportsbook-math](https://github.com/kennyhyder/sportsbook-math)

## License

MIT.

## Citation

```bibtex
@software{kalshi_py_client_2026,
  title  = {kalshi-py-client: Minimal Python client for the Kalshi REST + WebSocket API},
  author = {Hyder, Kenny},
  year   = {2026},
  url    = {https://github.com/kennyhyder/kalshi-py-client}
}
```

## Author

Kenny Hyder — [hyder.me](https://hyder.me) · [@kennyhyder](https://x.com/kennyhyder) · founder of [SportsBookISH](https://sportsbookish.com)
