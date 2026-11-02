import React from "react";
import { LogoMark } from "@/components/Logo";
import { fmtTime, fmtDay, useCountdown } from "@/lib/tv";

export default function OffAirSlate({ next, skew, reason }) {
  const { text } = useCountdown(next?.starts_at, skew);
  return (
    <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6 bg-[#060912] nx-tv-grain" data-testid="tv-off-air-slate">
      <LogoMark size={64} />
      <p className="mt-6 text-[11px] uppercase tracking-[0.35em] text-slate-400">NEXODUM TV</p>
      <h2 className="mt-2 font-serif font-black text-2xl sm:text-4xl text-white">FUERA DEL AIRE</h2>
      {reason && <p className="mt-2 text-sm text-slate-400" data-testid="tv-off-air-reason">{reason}</p>}
      {next ? (
        <div className="mt-8" data-testid="tv-off-air-next">
          <p className="text-xs uppercase tracking-widest text-nx-orange font-bold">Próximo programa</p>
          <p className="mt-1 text-lg text-white font-semibold">{next.title}</p>
          <p className="text-sm text-slate-400 capitalize">{fmtDay(next.starts_at)} · {fmtTime(next.starts_at)} h</p>
          <p className="mt-3 font-mono text-3xl text-white tabular-nums" data-testid="tv-off-air-countdown">{text}</p>
        </div>
      ) : (
        <p className="mt-8 text-sm text-slate-500">Historias que nos conectan</p>
      )}
    </div>
  );
}
