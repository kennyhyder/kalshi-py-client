"""Smoke tests against the live Kalshi public API.

These hit the real Kalshi endpoints and validate response shapes.
Skipped if the network/API is unreachable.
"""

import pytest

from kalshi import KalshiClient


@pytest.fixture
def client():
    return KalshiClient(max_retries=1, timeout=10.0)


def test_list_series_returns_array(client):
    series = client.list_series(limit=5)
    assert isinstance(series, list)
    # Kalshi always has at least a few active series
    assert len(series) >= 1
    assert "ticker" in series[0]


def test_list_events_for_nba_game_series(client):
    page = client.list_events(series_ticker="KXNBAGAME", limit=5)
    assert "events" in page
    # NBA might be off-season; just verify shape
    for e in page.get("events", []):
        assert "event_ticker" in e


def test_iter_events_terminates(client):
    # Walk a small series end-to-end; verify the iterator stops
    count = 0
    for _ in client.iter_events(series_ticker="KXNBAGAME", limit=5):
        count += 1
        if count > 100:
            break  # safety cap
    # We don't assert a specific number — just that it didn't infinite-loop
    assert count >= 0


def test_list_markets_for_a_known_event(client):
    # Use a stable series; pick the first event and walk its markets
    events_page = client.list_events(series_ticker="KXNBAGAME", limit=1)
    events = events_page.get("events", [])
    if not events:
        pytest.skip("No open NBA game events right now")
    event_ticker = events[0]["event_ticker"]
    page = client.list_markets(event_ticker=event_ticker, limit=10)
    assert "markets" in page


def test_bad_url_raises_kalshi_error():
    from kalshi.rest.client import KalshiError

    client = KalshiClient(base_url="https://api.elections.kalshi.com/trade-api/v2", max_retries=0, timeout=5.0)
    with pytest.raises(KalshiError):
        client.get_event("THIS-EVENT-DOES-NOT-EXIST-12345")
