import { Activity, BadgeDollarSign, Clock3, ShieldCheck } from "lucide-react";
import type { AnalysisResponse } from "../types/market";

interface Props {
  analysis: AnalysisResponse;
}

function signalTone(signal: AnalysisResponse["signal"]) {
  if (signal === "BUY") {
    return {
      badge: "bg-emerald-500/15 text-emerald-400 border-emerald-400/20",
      glow: "shadow-[0_0_40px_rgba(16,185,129,0.08)]",
    };
  }
  if (signal === "SELL") {
    return {
      badge: "bg-rose-500/15 text-rose-400 border-rose-400/20",
      glow: "shadow-[0_0_40px_rgba(244,63,94,0.08)]",
    };
  }
  return {
    badge: "bg-amber-500/15 text-amber-400 border-amber-400/20",
    glow: "shadow-[0_0_40px_rgba(245,158,11,0.08)]",
  };
}

export default function SignalCard({ analysis }: Props) {
  const tone = signalTone(analysis.signal);

  return (
    <div className={`terminal-card p-5 ${tone.glow}`}>
      <div className="mb-4 flex items-center justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.18em] text-slate-400">Actionable Signal</div>
          <h3 className="mt-1 text-xl font-semibold text-white">Trading Recommendation</h3>
        </div>
        <div className={`rounded-xl border px-4 py-2 text-sm font-semibold ${tone.badge}`}>
          {analysis.signal}
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <div className="rounded-xl border border-white/10 bg-black/20 p-4">
          <div className="mb-2 flex items-center gap-2 text-slate-300">
            <Activity size={16} />
            <span className="text-sm">Trend</span>
          </div>
          <div className="text-lg font-semibold text-white">{analysis.trend}</div>
        </div>

        <div className="rounded-xl border border-white/10 bg-black/20 p-4">
          <div className="mb-2 flex items-center gap-2 text-slate-300">
            <ShieldCheck size={16} />
            <span className="text-sm">Confidence</span>
          </div>
          <div className="text-lg font-semibold text-white">{analysis.confidence_score}%</div>
        </div>

        <div className="rounded-xl border border-white/10 bg-black/20 p-4">
          <div className="mb-2 flex items-center gap-2 text-slate-300">
            <Clock3 size={16} />
            <span className="text-sm">Target ROI ETA</span>
          </div>
          <div className="text-lg font-semibold text-white">
            {analysis.estimated_days_to_target_roi
              ? `${analysis.estimated_days_to_target_roi} days`
              : "N/A"}
          </div>
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-4">
        <div className="mb-2 flex items-center gap-2 text-sm text-slate-300">
          <BadgeDollarSign size={16} />
          ROI Summary
        </div>
        <p className="text-sm leading-6 text-slate-300">{analysis.roi_message}</p>
      </div>
    </div>
  );
}