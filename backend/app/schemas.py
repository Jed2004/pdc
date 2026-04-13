from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


SignalType = Literal["BUY", "SELL", "HOLD"]
TrendType = Literal[
    "Strong Bullish",
    "Bullish",
    "Consolidating",
    "Bearish",
    "Strong Bearish",
]


class TickerItem(BaseModel):
    symbol: str
    name: str
    sector: str


class OHLCVBar(BaseModel):
    time: int = Field(..., description="Unix timestamp in seconds")
    open: float
    high: float
    low: float
    close: float
    volume: int


class HistoryResponse(BaseModel):
    ticker: str
    interval: str
    bars: list[OHLCVBar]


class AnalysisResponse(BaseModel):
    ticker: str
    current_price: float
    price_change_pct: float
    volume: int

    sma_20: float
    sma_50: float
    ema_20: float
    ema_50: float
    rsi_14: float
    macd: float
    macd_signal: float
    volatility_20: float

    signal: SignalType
    trend: TrendType
    confidence_score: int

    target_roi: float
    estimated_days_to_target_roi: Optional[int]
    estimated_weeks_to_target_roi: Optional[float]
    roi_message: str


class DashboardResponse(BaseModel):
    ticker: str
    interval: str
    history: list[OHLCVBar]
    analysis: AnalysisResponse