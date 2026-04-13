from __future__ import annotations

import asyncio
import os
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import DEFAULT_BARS, DEFAULT_INTERVAL, DEFAULT_TARGET_ROI, TICKERS
from app.schemas import AnalysisResponse, DashboardResponse, HistoryResponse, TickerItem
from app.services.market import (
    build_dashboard,
    make_live_bar_stream_state,
    next_live_bar,
    serialize_bars,
    snapshot,
)

app = FastAPI(
    title="Real-Time Stock Market Dashboard API",
    version="1.0.0",
    description="Synthetic stock analytics and streaming API for a trading dashboard.",
)


FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/tickers", response_model=list[TickerItem])
def list_tickers():
    return [
        TickerItem(symbol=symbol, name=meta["name"], sector=meta["sector"])
        for symbol, meta in TICKERS.items()
    ]


@app.get("/api/stocks/{ticker}/history", response_model=HistoryResponse)
def stock_history(
    ticker: str,
    interval: str = Query(DEFAULT_INTERVAL),
    bars: int = Query(DEFAULT_BARS, ge=50, le=1500),
):
    try:
        snap = snapshot(ticker=ticker, interval=interval, bars=bars)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "ticker": snap.ticker,
        "interval": snap.interval,
        "bars": serialize_bars(snap.df),
    }


@app.get("/api/stocks/{ticker}/analysis", response_model=AnalysisResponse)
def stock_analysis(
    ticker: str,
    interval: str = Query(DEFAULT_INTERVAL),
    bars: int = Query(DEFAULT_BARS, ge=50, le=1500),
    target_roi: float = Query(DEFAULT_TARGET_ROI, ge=0.01, le=0.50),
):
    try:
        snap = snapshot(ticker=ticker, interval=interval, bars=bars, target_roi=target_roi)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return snap.analysis


@app.get("/api/stocks/{ticker}/dashboard", response_model=DashboardResponse)
def stock_dashboard(
    ticker: str,
    interval: str = Query(DEFAULT_INTERVAL),
    bars: int = Query(DEFAULT_BARS, ge=50, le=1500),
    target_roi: float = Query(DEFAULT_TARGET_ROI, ge=0.01, le=0.50),
):
    try:
        return build_dashboard(ticker=ticker, interval=interval, bars=bars, target_roi=target_roi)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.websocket("/ws/stocks/{ticker}")
async def stream_stock(
    websocket: WebSocket,
    ticker: str,
    interval: str = DEFAULT_INTERVAL,
):
    await websocket.accept()

    try:
        state = make_live_bar_stream_state(ticker=ticker, interval=interval, bars=DEFAULT_BARS)
    except ValueError:
        await websocket.close(code=1008)
        return

    try:
        while True:
            payload = next_live_bar(state)
            await websocket.send_json(payload)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        return