import React from "react";

const STYLES = {
  live: "bg-red-600 text-white",
  breaking: "bg-red-600 text-white",
  recorded: "bg-white/10 text-white border border-white/20",
  off_air: "bg-slate-700 text-slate-200",
};

export default function StateBadge({ state, label }) {
  const isLive = state === "live" || state === "breaking";
  return (
    <span data-testid="tv-state-badge" data-state={state}
      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-sm text-[11px] font-black uppercase tracking-[0.18em] ${STYLES[state] || STYLES.off_air}`}>
      {isLive && <span className="nx-live-dot inline-block w-2 h-2 rounded-full bg-white" />}
      {!isLive && <span className={`inline-block w-2 h-2 rounded-full ${state === "recorded" ? "bg-nx-orange" : "bg-slate-400"}`} />}
      {label || "FUERA DEL AIRE"}
    </span>
  );
}
