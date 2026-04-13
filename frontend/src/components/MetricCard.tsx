import type { ReactNode } from "react";

interface Props {
  title: string;
  value: string;
  subtitle?: string;
  icon?: ReactNode;
  accent?: "emerald" | "red" | "blue" | "amber" | "slate";
}

const accentStyles = {
  emerald: "from-emerald-500/20 to-emerald-500/5 text-emerald-400",
  red: "from-rose-500/20 to-rose-500/5 text-rose-400",
  blue: "from-blue-500/20 to-blue-500/5 text-blue-400",
  amber: "from-amber-500/20 to-amber-500/5 text-amber-400",
  slate: "from-slate-500/20 to-slate-500/5 text-slate-300",
};

export default function MetricCard({
  title,
  value,
  subtitle,
  icon,
  accent = "slate",
}: Props) {
  return (
    <div className="terminal-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="text-xs uppercase tracking-[0.18em] text-slate-400">{title}</div>
        </div>
        {icon ? (
          <div className={`rounded-xl bg-gradient-to-br p-2 ${accentStyles[accent]}`}>{icon}</div>
        ) : null}
      </div>

      <div className="text-2xl font-semibold text-white">{value}</div>
      {subtitle ? <div className="mt-1 text-sm text-slate-400">{subtitle}</div> : null}
    </div>
  );
}