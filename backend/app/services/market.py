from __future__ import annotations

import math
import time
import zlib
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from app.config import (
    DEFAULT_BARS,
    DEFAULT_INTERVAL,
    DEFAULT_TARGET_ROI,
    INTERVAL_TO_MINUTES,
    TICKERS,
    TRADING_DAYS_PER_YEAR,
    TRADING_MINUTES_PER_DAY,
)


@dataclass
class MarketSnapshot:
    ticker: str
    interval: str
    df: pd.DataFrame
    analysis: dict


def _stable_seed(text: str) -> int:
    return zlib.crc32(text.encode("utf-8")) & 0xFFFFFFFF


def _validate_ticker(ticker: str) -> str:
    ticker = ticker.upper().strip()
    if ticker not in TICKERS:
        raise ValueError(f"Unsupported ticker '{ticker}'.")
    return ticker


def _validate_interval(interval: str) -> str:
    interval = interval.lower().strip()
    if interval not in INTERVAL_TO_MINUTES:
        raise ValueError(f"Unsupported interval '{interval}'.")
    return interval


def _bars_per_year(interval_minutes: int) -> float:
    bars_per_day = TRADING_MINUTES_PER_DAY / interval_minutes
    return bars_per_day * TRADING_DAYS_PER_YEAR


def _generate_time_index(interval_minutes: int, bars: int) -> pd.DatetimeIndex:
    freq = f"{interval_minutes}min"
    end = pd.Timestamp.utcnow().floor(freq)
    return pd.date_range(end=end, periods=bars, freq=freq, tz="UTC")


def generate_ohlcv(
    ticker: str,
    interval: str = DEFAULT_INTERVAL,
    bars: int = DEFAULT_BARS,
) -> pd.DataFrame:
    ticker = _validate_ticker(ticker)
    interval = _validate_interval(interval)

    meta = TICKERS[ticker]
    interval_minutes = INTERVAL_TO_MINUTES[interval]
    steps_per_year = _bars_per_year(interval_minutes)

    seed = _stable_seed(f"{ticker}-{interval}-{bars}")
    rng = np.random.default_rng(seed)

    dt = 1.0 / steps_per_year
    mu = meta["annual_drift"]
    sigma = meta["annual_vol"]

    timestamps = _generate_time_index(interval_minutes, bars)

    seasonal_vol = 1.0 + 0.18 * np.sin(np.linspace(0, 4 * np.pi, bars))
    correlated_noise = pd.Series(rng.normal(0, 1, bars)).rolling(6, min_periods=1).mean().values
    eps = 0.75 * rng.normal(0, 1, bars) + 0.25 * correlated_noise

    drift_component = (mu - 0.5 * sigma**2) * dt
    diffusion_component = sigma * np.sqrt(dt) * eps * seasonal_vol

    medium_trend = 0.0006 * np.sin(np.linspace(0, 2.7 * np.pi, bars))
    mean_reversion = np.zeros(bars)
    for i in range(1, bars):
        mean_reversion[i] = -0.06 * mean_reversion[i - 1] + rng.normal(0, sigma * np.sqrt(dt) * 0.12)

    log_returns = drift_component + diffusion_component + medium_trend + mean_reversion
    close = meta["base_price"] * np.exp(np.cumsum(log_returns))

    gap_noise = rng.normal(0, sigma * np.sqrt(dt) * 0.18, bars)
    open_ = np.r_[close[0] * np.exp(gap_noise[0]), close[:-1] * np.exp(gap_noise[1:])]

    intrabar_spread = np.maximum(0.0015, rng.normal(0.0045, 0.0016, bars))
    high = np.maximum(open_, close) * (1 + intrabar_spread)
    low = np.minimum(open_, close) * (1 - intrabar_spread)

    move_scale = np.clip(np.abs(log_returns) / max(sigma * np.sqrt(dt), 1e-8), 0, 4.5)
    volume = (
        meta["avg_volume"]
        / max(TRADING_MINUTES_PER_DAY / interval_minutes, 1)
        * (1 + 1.8 * move_scale)
        * rng.uniform(0.88, 1.18, bars)
    ).astype(int)

    df = pd.DataFrame(
        {
            "time": timestamps,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        }
    )

    return add_indicators(df)


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["returns"] = df["close"].pct_change().fillna(0.0)

    df["sma_20"] = df["close"].rolling(20, min_periods=1).mean()
    df["sma_50"] = df["close"].rolling(50, min_periods=1).mean()

    df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()

    delta = df["close"].diff().fillna(0.0)
    gain = delta.clip(lower=0).rolling(14, min_periods=14).mean()
    loss = (-delta.clip(upper=0)).rolling(14, min_periods=14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi_14"] = (100 - (100 / (1 + rs))).fillna(50.0)

    ema_12 = df["close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    df["volatility_20"] = df["returns"].rolling(20, min_periods=5).std().fillna(0.0)

    return df


def classify_trend(df: pd.DataFrame) -> str:
    recent = df.tail(30).copy()
    if len(recent) < 10:
        return "Consolidating"

    ema_spread = recent["ema_20"].iloc[-1] / recent["ema_50"].iloc[-1] - 1
    return_20 = recent["close"].iloc[-1] / recent["close"].iloc[0] - 1
    vol = recent["volatility_20"].iloc[-1]

    if ema_spread > 0.015 and return_20 > 0.03:
        return "Strong Bullish"
    if ema_spread > 0.004 and return_20 > 0:
        return "Bullish"
    if ema_spread < -0.015 and return_20 < -0.03:
        return "Strong Bearish"
    if ema_spread < -0.004 and return_20 < 0:
        return "Bearish"

    if vol < recent["returns"].std() * 1.15:
        return "Consolidating"
    return "Consolidating"


def generate_signal(df: pd.DataFrame) -> str:
    row = df.iloc[-1]

    bullish_cross = row["ema_20"] > row["ema_50"]
    bearish_cross = row["ema_20"] < row["ema_50"]

    price_above_fast = row["close"] > row["ema_20"]
    price_below_fast = row["close"] < row["ema_20"]

    rsi = row["rsi_14"]
    macd_hist = row["macd_hist"]

    if bullish_cross and price_above_fast and macd_hist > 0 and rsi < 72:
        return "BUY"

    if bearish_cross and price_below_fast and macd_hist < 0 and rsi > 28:
        return "SELL"

    return "HOLD"


def _signal_backtest_score(df: pd.DataFrame) -> float:
    if len(df) < 90:
        return 0.55

    scores = []
    for i in range(55, len(df) - 3):
        sub = df.iloc[: i + 1]
        signal = generate_signal(sub)
        future_return = df["close"].iloc[i + 3] / df["close"].iloc[i] - 1

        if signal == "BUY":
            scores.append(1.0 if future_return > 0 else 0.0)
        elif signal == "SELL":
            scores.append(1.0 if future_return < 0 else 0.0)
        else:
            scores.append(0.5)

    return float(np.mean(scores)) if scores else 0.55


def confidence_score(df: pd.DataFrame, signal: str, trend: str) -> int:
    row = df.iloc[-1]

    ema_gap = abs(row["ema_20"] / row["ema_50"] - 1)
    macd_strength = abs(row["macd_hist"])
    vol = float(row["volatility_20"])
    rsi = float(row["rsi_14"])

    trend_bonus = {
        "Strong Bullish": 10,
        "Bullish": 6,
        "Consolidating": 2,
        "Bearish": 6,
        "Strong Bearish": 10,
    }[trend]

    base = 55
    base += min(18, ema_gap * 1200)
    base += min(12, macd_strength * 35)
    base += trend_bonus

    if signal == "BUY" and 45 <= rsi <= 68:
        base += 6
    elif signal == "SELL" and 32 <= rsi <= 55:
        base += 6
    elif signal == "HOLD":
        base += 2

    if vol > 0.012:
        base -= 6
    elif vol < 0.0045:
        base += 3

    hit_rate = _signal_backtest_score(df)
    base += (hit_rate - 0.5) * 35

    return int(np.clip(round(base), 35, 96))


def estimate_roi_time(df: pd.DataFrame, target_roi: float) -> tuple[Optional[int], Optional[float], str]:
    recent = df.tail(80).copy()
    if len(recent) < 20:
        return None, None, "Insufficient history to estimate ROI."

    returns = recent["returns"]
    avg_bar_return = float(returns.mean())
    bar_vol = float(returns.std())

    bars_per_day = max(len(recent) / 5.0, 1.0)  # loose scaling for synthetic estimate
    expected_daily_return = avg_bar_return * bars_per_day

    trend = classify_trend(df)
    if trend in ("Strong Bearish", "Bearish"):
        expected_daily_return *= 0.65
    elif trend == "Consolidating":
        expected_daily_return *= 0.85
    elif trend == "Strong Bullish":
        expected_daily_return *= 1.15

    expected_daily_return = max(expected_daily_return, -0.02)

    if expected_daily_return <= 0.0001:
        return None, None, "Target ROI is not likely under current conditions."

    raw_days = math.log(1 + target_roi) / max(expected_daily_return, 1e-6)
    risk_adjustment = 1 + min(1.5, bar_vol * 35)
    days = max(1, int(round(raw_days * risk_adjustment)))
    weeks = round(days / 5, 1)

    return days, weeks, f"Estimated {days} trading day(s) to reach {target_roi:.0%}."

def build_analysis(
    ticker: str,
    df: pd.DataFrame,
    target_roi: float = DEFAULT_TARGET_ROI,
) -> dict:
    ticker = _validate_ticker(ticker)
    row = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else row

    signal = generate_signal(df)
    trend = classify_trend(df)
    confidence = confidence_score(df, signal, trend)
    days, weeks, roi_message = estimate_roi_time(df, target_roi)

    return {
        "ticker": ticker,
        "current_price": round(float(row["close"]), 2),
        "price_change_pct": round(float((row["close"] / prev["close"] - 1) * 100), 2),
        "volume": int(row["volume"]),
        "sma_20": round(float(row["sma_20"]), 2),
        "sma_50": round(float(row["sma_50"]), 2),
        "ema_20": round(float(row["ema_20"]), 2),
        "ema_50": round(float(row["ema_50"]), 2),
        "rsi_14": round(float(row["rsi_14"]), 2),
        "macd": round(float(row["macd"]), 4),
        "macd_signal": round(float(row["macd_signal"]), 4),
        "volatility_20": round(float(row["volatility_20"] * 100), 3),
        "signal": signal,
        "trend": trend,
        "confidence_score": confidence,
        "target_roi": target_roi,
        "estimated_days_to_target_roi": days,
        "estimated_weeks_to_target_roi": weeks,
        "roi_message": roi_message,
    }


def snapshot(
    ticker: str,
    interval: str = DEFAULT_INTERVAL,
    bars: int = DEFAULT_BARS,
    target_roi: float = DEFAULT_TARGET_ROI,
) -> MarketSnapshot:
    df = generate_ohlcv(ticker=ticker, interval=interval, bars=bars)
    analysis = build_analysis(ticker, df, target_roi=target_roi)
    return MarketSnapshot(ticker=ticker, interval=interval, df=df, analysis=analysis)


def serialize_bars(df: pd.DataFrame) -> list[dict]:
    out = []
    for _, row in df.iterrows():
        out.append(
            {
                "time": int(row["time"].timestamp()),
                "open": round(float(row["open"]), 2),
                "high": round(float(row["high"]), 2),
                "low": round(float(row["low"]), 2),
                "close": round(float(row["close"]), 2),
                "volume": int(row["volume"]),
            }
        )
    return out


def build_dashboard(
    ticker: str,
    interval: str = DEFAULT_INTERVAL,
    bars: int = DEFAULT_BARS,
    target_roi: float = DEFAULT_TARGET_ROI,
) -> dict:
    snap = snapshot(ticker=ticker, interval=interval, bars=bars, target_roi=target_roi)
    return {
        "ticker": snap.ticker,
        "interval": snap.interval,
        "history": serialize_bars(snap.df),
        "analysis": snap.analysis,
    }


def make_live_bar_stream_state(ticker: str, interval: str = DEFAULT_INTERVAL, bars: int = DEFAULT_BARS) -> dict:
    snap = snapshot(ticker=ticker, interval=interval, bars=bars)
    last_bar = serialize_bars(snap.df.tail(1))[0]

    return {
        "ticker": ticker,
        "interval": interval,
        "last_price": last_bar["close"],
        "current_bar": {
            "time": last_bar["time"],
            "open": last_bar["close"],
            "high": last_bar["close"],
            "low": last_bar["close"],
            "close": last_bar["close"],
            "volume": max(1, int(last_bar["volume"] * 0.04)),
        },
        "rng": np.random.default_rng(_stable_seed(f"ws-{ticker}-{time.time_ns()}")),
    }


def next_live_bar(state: dict) -> dict:
    ticker = state["ticker"]
    interval = state["interval"]
    meta = TICKERS[ticker]
    rng = state["rng"]

    interval_minutes = INTERVAL_TO_MINUTES[interval]
    bucket_seconds = interval_minutes * 60
    now = int(time.time())
    bucket_time = now - (now % bucket_seconds)

    current = state["current_bar"]

    if current["time"] != bucket_time:
        open_price = state["last_price"]
        current = {
            "time": bucket_time,
            "open": round(open_price, 2),
            "high": round(open_price, 2),
            "low": round(open_price, 2),
            "close": round(open_price, 2),
            "volume": 0,
        }

    bar_sigma = meta["annual_vol"] / math.sqrt(TRADING_DAYS_PER_YEAR * (TRADING_MINUTES_PER_DAY / interval_minutes))
    shock = rng.normal(meta["annual_drift"] / 20000, bar_sigma / 7)

    new_close = max(1.0, current["close"] * (1 + shock))
    current["close"] = round(float(new_close), 2)
    current["high"] = round(max(current["high"], current["close"]), 2)
    current["low"] = round(min(current["low"], current["close"]), 2)
    current["volume"] += int(rng.integers(100, 1500))

    state["last_price"] = current["close"]
    state["current_bar"] = current

    return {
        "ticker": ticker,
        "type": "bar",
        "bar": current,
        "lastPrice": current["close"],
    }