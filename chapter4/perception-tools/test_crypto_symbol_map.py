"""Offline regression test for the ticker-to-CoinGecko-id mapping in get_crypto_price."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))

import public_data_tools  # noqa: E402


class FakeResponse:
    def __init__(self, coin_id: str):
        self._coin_id = coin_id

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            self._coin_id: {
                "usd": 1.0,
                "usd_market_cap": 100.0,
                "usd_24h_vol": 10.0,
                "usd_24h_change": 0.5,
                "last_updated_at": 1700000000,
            }
        }


def _query(monkeypatch, symbol: str) -> tuple[dict, dict]:
    observed: dict[str, object] = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        observed["params"] = params
        return FakeResponse(params["ids"])

    monkeypatch.setattr(public_data_tools.requests, "get", fake_get)
    result = asyncio.run(public_data_tools.get_crypto_price(symbol, "usd"))
    return observed["params"], json.loads(result.text)


def test_xno_ticker_maps_to_nano_coin_id(monkeypatch):
    params, data = _query(monkeypatch, "XNO")
    assert params["ids"] == "nano"
    assert data["success"] is True
    assert data["message"]["coin_id"] == "nano"
    assert data["message"]["symbol"] == "XNO"


def test_existing_tickers_still_map(monkeypatch):
    params, data = _query(monkeypatch, "btc")
    assert params["ids"] == "bitcoin"
    assert data["success"] is True
