import { Search, TrendingUp } from "lucide-react";
import type { TickerItem } from "../types/market";

interface Props {
  tickers: TickerItem[];
  selectedTicker: string;
  search: string;
  onSearchChange: (value: string) => void;
  onSelectTicker: (ticker: string) => void;
}

export default function TickerSidebar({
  tickers,
  selectedTicker,
  search,
  onSearchChange,
  onSelectTicker,
}: Props) {
  const filtered = tickers.filter(
    (t) =>
      t.symbol.toLowerCase().includes(search.toLowerCase()) ||
      t.name.toLowerCase().includes(search.toLowerCase()) ||
      t.sector.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <aside className="terminal-card flex h-full w-full flex-col overflow-hidden">
      <div className="border-b border-white/10 p-4">
        <div className="mb-4 flex items-center gap-3">
          <div className="rounded-xl bg-emerald-500/20 p-2 text-emerald-400">
            <TrendingUp size={20} />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Market Watch</h2>
            <p className="text-xs text-slate-400">Search and focus a ticker</p>
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-black/20 px-3 py-2">
          <Search size={16} className="text-slate-400" />
          <input
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search AAPL, MSFT, TSLA..."
            className="w-full bg-transparent text-sm text-white outline-none placeholder:text-slate-500"
          />
        </div>
      </div>

      <div className="scroll-thin flex-1 overflow-y-auto p-3">
        <div className="space-y-2">
          {filtered.map((ticker) => {
            const isActive = ticker.symbol === selectedTicker;
            return (
              <button
                key={ticker.symbol}
                onClick={() => onSelectTicker(ticker.symbol)}
                className={[
                  "w-full rounded-xl border px-4 py-3 text-left transition-all",
                  isActive
                    ? "border-emerald-400/30 bg-emerald-400/10 shadow-[0_0_0_1px_rgba(16,185,129,0.15)]"
                    : "border-white/8 bg-white/4 hover:bg-white/8",
                ].join(" ")}
              >
                <div className="flex items-center justify-between">
                  <div className="text-sm font-semibold text-white">{ticker.symbol}</div>
                  <div className="rounded-md bg-white/6 px-2 py-0.5 text-[10px] text-slate-300">
                    {ticker.sector}
                  </div>
                </div>
                <div className="mt-1 line-clamp-1 text-xs text-slate-400">{ticker.name}</div>
              </button>
            );
          })}
        </div>
      </div>
    </aside>
  );
}
``