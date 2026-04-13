export type SignalType = "BUY" | "SELL" | "HOLD";

export type TrendType =
  | "Strong Bullish"
  | "Bullish"
  | "Consolidating"
  | "Bearish"
  | "Strong Bearish";

export interface TickerItem {
  symbol: string;
  name: string;
  sector: string;
}

export interface OHLCVBar {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface AnalysisResponse {
  ticker: string;
  current_price: number;
  price_change_pct: number;
  volume: number;

  sma_20: number;
  sma_50: number;
  ema_20: number;
  ema_50: number;
  rsi_14: number;
  macd: number;
  macd_signal: number;
  volatility_20: number;

  signal: SignalType;
  trend: TrendType;
  confidence_score: number;

  target_roi: number;
  estimated_days_to_target_roi: number | null;
  estimated_weeks_to_target_roi: number | null;
  roi_message: string;
}

export interface DashboardResponse {
  ticker: string;
  interval: string;
  history: OHLCVBar[];
  analysis: AnalysisResponse;
}

export interface LiveBarMessage {
  ticker: string;
  type: "bar";
  bar: OHLCVBar;
  lastPrice: number;
}