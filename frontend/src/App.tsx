import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  CandlestickChart as CandlestickIcon,
  Gauge,
  TimerReset,
  Waves,
} from "lucide-react";

import CandlestickChart from "./components/CandlestickChart";
import MetricCard from "./components/MetricCard";
import SignalCard from "./components/SignalCard";
import TickerSidebar from "./components/TickerSidebar";
import { createTickerSocket, fetchDashboard, fetchTickers } from "./lib/api";
import type {
  DashboardResponse,
  LiveBarMessage,
  OHLCVBar,
  TickerItem,
} from "./types/market";

export default function App() {
  const [tickers, setTickers] = useState<TickerItem[]>([]);
  const [search, setSearch] = useState("");
  const [selectedTicker, setSelectedTicker] = useState("AAPL");
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [liveBar, setLiveBar] = useState<OHLCVBar | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    async function init() {
      try {
        setLoading(true);
        const list = await fetchTickers();
        setTickers(list);
        if (list.length > 0) {
          setSelectedTicker((prev) =>
            list.some((t) => t.symbol === prev) ? prev : list[0].symbol
          );
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to initialize.");
      } finally {
        setLoading(false);
      }
    }

    init();
  }, []);

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      try {
        setError(null);
        setLoading(true);
        setLiveBar(null);

        const data = await fetchDashboard(selectedTicker, "5m", 300, 0.05);
        if (!mounted) return;
        setDashboard(data);
      } catch (err) {
        if (!mounted) return;
        setError(err instanceof Error ? err.message : "Failed to load dashboard.");
      } finally {
        if (mounted) setLoading(false);
      }
    }

    loadDashboard();

    if (socketRef.current) {
      socketRef.current.close();
      socketRef.current = null;
    }

    const ws = createTickerSocket(selectedTicker, "5m");
    socketRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const message: LiveBarMessage = JSON.parse(event.data);
        setLiveBar(message.bar);
      } catch {
        // ignore malformed messages
      }
    };

    ws.onerror = () => {
      // silent: API remains usable without WS
    };

    return () => {
      mounted = false;
      ws.close();
    };
  }, [selectedTicker]);

  const mergedHistory = useMemo(() => {
    if (!dashboard) return [];
    if (!liveBar) return dashboard.history;

    const history = [...dashboard.history];
    const last = history[history.length - 1];

    if (!last) return history;

    if (last.time === liveBar.time) {
      history[history.length - 1] = liveBar;
      return history;
    }

    if (liveBar.time > last.time) {
      history.push(liveBar);
      return history.slice(-300);
    }

    return history;
  }, [dashboard, liveBar]);

  const analysis = dashboard?.analysis;

  const livePrice =
    liveBar?.close ??
    analysis?.current_price ??
    mergedHistory[mergedHistory.length - 1]?.close ??
    0;

  const priceAccent =
    (analysis?.price_change_pct ?? 0) >= 0 ? "emerald" : "red";

  return (
    <div className="terminal-grid min-h-screen p-4 md:p-6">
      <div className="mx-auto grid min-h-[calc(100vh-2rem)] max-w-[1800px] gap-4 lg:grid-cols-[300px_1fr]">
        <div className="min-h-0">
          <TickerSidebar
            tickers={tickers}
            selectedTicker={selectedTicker}
            search={search}
            onSearchChange={setSearch}
            onSelectTicker={setSelectedTicker}
          />
        </div>

        <main className="min-h-0 space-y-4">
          <header className="terminal-card flex flex-col gap-4 p-5 xl:flex-row xl:items-center xl:justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                Real-Time Stock Intelligence
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <h1 className="text-3xl font-bold text-white">{selectedTicker}</h1>
                <span className="rounded-xl border border-white/10 bg-white/5 px-3 py-1 text-sm text-slate-300">
                  Big Data Dashboard
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-400">
                Historical analytics + simulated real-time forecasting + trading signals
              </p>
            </div>

            <div className="flex items-center gap-4">
              <div className="rounded-2xl border border-white/10 bg-black/20 px-5 py-3">
                <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                  Live Price
                </div>
                <div className="mt-1 flex items-center gap-2">
                  <span className="text-2xl font-semibold text-white">
                    ${livePrice.toFixed(2)}
                  </span>
                  {(analysis?.price_change_pct ?? 0) >= 0 ? (
                    <ArrowUpRight className="text-emerald-400" size={18} />
                  ) : (
                    <ArrowDownRight className="text-rose-400" size={18} />
                  )}
                </div>
              </div>
            </div>
          </header>

          {loading && (
            <div className="terminal-card flex min-h-[300px] items-center justify-center p-10">
              <div className="text-slate-300">Loading dashboard...</div>
            </div>
          )}

          {error && (
            <div className="terminal-card border border-rose-500/20 bg-rose-500/10 p-5 text-rose-200">
              {error}
            </div>
          )}

          {!loading && dashboard && analysis && (
            <>
              <section className="grid gap-4 xl:grid-cols-[1.8fr_1fr]">
                <CandlestickChart
                  data={mergedHistory}
                  liveBar={liveBar}
                  title={`${selectedTicker} • 5m Candlestick`}
                />

                <div className="space-y-4">
                  <SignalCard analysis={analysis} />

                  <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-1">
                    <MetricCard
                      title="Current Momentum"
                      value={`${analysis.rsi_14.toFixed(2)} RSI`}
                      subtitle="Relative Strength Index (14)"
                      icon={<Activity size={18} />}
                      accent="blue"
                    />
                    <MetricCard
                      title="Volatility"
                      value={`${analysis.volatility_20.toFixed(3)}%`}
                      subtitle="20-period rolling volatility"
                      icon={<Waves size={18} />}
                      accent="amber"
                    />
                  </div>
                </div>
              </section>

              <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                <MetricCard
                  title="Price Change"
                  value={`${analysis.price_change_pct >= 0 ? "+" : ""}${analysis.price_change_pct.toFixed(2)}%`}
                  subtitle="vs previous close"
                  icon={
                    analysis.price_change_pct >= 0 ? (
                      <ArrowUpRight size={18} />
                    ) : (
                      <ArrowDownRight size={18} />
                    )
                  }
                  accent={priceAccent}
                />

                <MetricCard
                  title="EMA Spread"
                  value={`${((analysis.ema_20 / analysis.ema_50 - 1) * 100).toFixed(2)}%`}
                  subtitle={`EMA20 ${analysis.ema_20.toFixed(2)} vs EMA50 ${analysis.ema_50.toFixed(2)}`}
                  icon={<CandlestickIcon size={18} />}
                  accent="emerald"
                />

                <MetricCard
                  title="MACD"
                  value={analysis.macd.toFixed(4)}
                  subtitle={`Signal line ${analysis.macd_signal.toFixed(4)}`}
                  icon={<BarChart3 size={18} />}
                  accent="blue"
                />

                <MetricCard
                  title="Target ROI Window"
                  value={
                    analysis.estimated_weeks_to_target_roi
                      ? `${analysis.estimated_weeks_to_target_roi} weeks`
                      : "Not likely"
                  }
                  subtitle={`Target ${(analysis.target_roi * 100).toFixed(0)}% return`}
                  icon={<TimerReset size={18} />}
                  accent="amber"
                />
              </section>

              <section className="grid gap-4 xl:grid-cols-2">
                <div className="terminal-card p-5">
                  <div className="mb-4 flex items-center gap-2">
                    <Gauge className="text-blue-400" size={18} />
                    <h3 className="text-lg font-semibold text-white">Signal Engine Inputs</h3>
                  </div>

                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                      <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                        SMA 20
                      </div>
                      <div className="mt-2 text-xl font-semibold text-white">
                        {analysis.sma_20.toFixed(2)}
                      </div>
                    </div>

                    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                      <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                        SMA 50
                      </div>
                      <div className="mt-2 text-xl font-semibold text-white">
                        {analysis.sma_50.toFixed(2)}
                      </div>
                    </div>

                    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                      <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                        EMA 20
                      </div>
                      <div className="mt-2 text-xl font-semibold text-white">
                        {analysis.ema_20.toFixed(2)}
                      </div>
                    </div>

                    <div className="rounded-xl border border-white/10 bg-black/20 p-4">
                      <div className="text-xs uppercase tracking-[0.18em] text-slate-400">
                        EMA 50
                      </div>
                      <div className="mt-2 text-xl font-semibold text-white">
                        {analysis.ema_50.toFixed(2)}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="terminal-card p-5">
                  <div className="mb-4 flex items-center gap-2">
                    <BarChart3 className="text-emerald-400" size={18} />
                    <h3 className="text-lg font-semibold text-white">System Interpretation</h3>
                  </div>

                  <div className="space-y-3 text-sm leading-7 text-slate-300">
                    <p>
                      <span className="font-semibold text-white">Signal:</span> {analysis.signal}
                    </p>
                    <p>
                      <span className="font-semibold text-white">Trend:</span> {analysis.trend}
                    </p>
                    <p>
                      <span className="font-semibold text-white">Confidence:</span>{" "}
                      {analysis.confidence_score}% based on EMA spread, MACD histogram, RSI zone,
                      volatility stability, and a rolling synthetic backtest of the signal logic.
                    </p>
                    <p>
                      <span className="font-semibold text-white">ROI Window:</span>{" "}
                      {analysis.roi_message}
                    </p>
                    <p>
                      <span className="font-semibold text-white">Volume:</span>{" "}
                      {analysis.volume.toLocaleString()}
                    </p>
                  </div>
                </div>
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  );
}