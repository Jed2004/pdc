from __future__ import annotations

TICKERS = {
    "AAPL": {
        "name": "Apple Inc.",
        "base_price": 189.50,
        "annual_drift": 0.18,
        "annual_vol": 0.28,
        "avg_volume": 72_000_000,
        "sector": "Technology",
    },
    "MSFT": {
        "name": "Microsoft Corporation",
        "base_price": 421.00,
        "annual_drift": 0.16,
        "annual_vol": 0.24,
        "avg_volume": 31_000_000,
        "sector": "Technology",
    },
    "TSLA": {
        "name": "Tesla, Inc.",
        "base_price": 215.00,
        "annual_drift": 0.22,
        "annual_vol": 0.55,
        "avg_volume": 110_000_000,
        "sector": "Automotive",
    },
    "NVDA": {
        "name": "NVIDIA Corporation",
        "base_price": 943.00,
        "annual_drift": 0.25,
        "annual_vol": 0.42,
        "avg_volume": 54_000_000,
        "sector": "Semiconductors",
    },
    "AMZN": {
        "name": "Amazon.com, Inc.",
        "base_price": 183.00,
        "annual_drift": 0.15,
        "annual_vol": 0.29,
        "avg_volume": 45_000_000,
        "sector": "Consumer Cyclical",
    },
    "GOOGL": {
        "name": "Alphabet Inc.",
        "base_price": 171.00,
        "annual_drift": 0.14,
        "annual_vol": 0.23,
        "avg_volume": 29_000_000,
        "sector": "Communication Services",
    },
}

INTERVAL_TO_MINUTES = {
    "1m": 1,
    "5m": 5,
    "15m": 15,
    "30m": 30,
    "1h": 60,
}

DEFAULT_INTERVAL = "5m"
DEFAULT_BARS = 300
DEFAULT_TARGET_ROI = 0.05
TRADING_DAYS_PER_YEAR = 252
TRADING_MINUTES_PER_DAY = 390
