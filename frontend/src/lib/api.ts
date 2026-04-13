import type { DashboardResponse, TickerItem } from "../types/market";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const WS_BASE = API_BASE.replace(/^http/, "ws");

export async function fetchTickers(): Promise<TickerItem[]> {
  const res = await fetch(`${API_BASE}/api/tickers`);
  if (!res.ok) throw new Error("Failed to load tickers.");
  return res.json();
}

export async function fetchDashboard(
  ticker: string,
  interval = "5m",
  bars = 300,
  targetRoi = 0.05
): Promise<DashboardResponse> {
  const url = new URL(`${API_BASE}/api/stocks/${ticker}/dashboard`);
  url.searchParams.set("interval", interval);
  url.searchParams.set("bars", String(bars));
  url.searchParams.set("target_roi", String(targetRoi));

  const res = await fetch(url.toString());
  if (!res.ok) throw new Error("Failed to load dashboard data.");
  return res.json();
}

export function createTickerSocket(ticker: string, interval = "5m"): WebSocket {
  const url = `${WS_BASE}/ws/stocks/${ticker}?interval=${interval}`;
  return new WebSocket(url);
}
``