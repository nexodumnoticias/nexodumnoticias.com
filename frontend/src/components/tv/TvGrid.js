import React, { useEffect, useMemo, useState } from "react";
import api from "@/lib/api";
import { WEEKDAYS, GENRES, TZ } from "@/lib/tv";

function todayIndex() {
  const wd = new Date().toLocaleDateString("en-US", { timeZone: TZ, weekday: "short" });
  return ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(wd);
}

export default function TvGrid({ nowIso }) {
  const [items, setItems] = useState([]);
  const [day, setDay] = useState(todayIndex());
  useEffect(() => { api.get("/tv/schedule").then((r) => setItems(r.data.items)).catch(() => {}); }, []);
  const list = useMemo(() => items.filter((i) => i.weekday === day), [items, day]);
  const now = nowIso ? new Date(nowIso).getTime() : Date.now();

  return (
    <section data-testid="tv-grid">
      <div className="flex items-end justify-between flex-wrap gap-4 mb-6">
        <div>
          <p className="text-[11px] uppercase tracking-[0.3em] text-nx-orange font-bold">Grilla semanal</p>
          <h2 className="font-serif font-black text-3xl text-white mt-1">Programación</h2>
        </div>
        <p className="text-xs text-slate-500">Horario de Argentina (GMT-3)</p>
      </div>
      <div className="flex gap-1 overflow-x-auto pb-2 mb-4" role="tablist">
        {WEEKDAYS.map((w, i) => (
          <button key={w} onClick={() => setDay(i)} data-testid={`tv-grid-day-${i}`}
            className={`px-4 py-2 text-xs font-bold uppercase tracking-wider whitespace-nowrap transition-colors ${day === i ? "bg-nx-orange text-white" : "bg-white/5 text-slate-300 hover:bg-white/10"}`}>
            {w}{i === todayIndex() ? " · hoy" : ""}
          </button>
        ))}
      </div>
      {list.length === 0 ? (
        <p className="text-sm text-slate-500 py-10 border border-dashed border-white/10 text-center" data-testid="tv-grid-empty">
          Sin programas en grilla para este día. Se emite la continuidad de NEXODUM TV.
        </p>
      ) : (
        <ul className="divide-y divide-white/5 border-y border-white/5">
          {list.map((s) => {
            const onAir = new Date(s.starts_at).getTime() <= now && now < new Date(s.ends_at).getTime();
            return (
              <li key={s.slot_id + s.starts_at} data-testid={`tv-grid-item-${s.slot_id}`}
                className={`grid grid-cols-[90px_1fr_auto] gap-4 items-center py-4 px-2 ${onAir ? "bg-nx-orange/10" : ""}`}>
                <span className="font-mono text-sm text-slate-300 tabular-nums">{s.start}–{s.end}</span>
                <div>
                  <p className="text-white font-semibold">{s.title}</p>
                  <p className="text-xs text-slate-500">{GENRES[s.genre] || "Programa"}{s.host ? ` · Conduce ${s.host}` : ""}{s.origin ? ` · Fuente: ${s.origin}` : ""}</p>
                </div>
                <span className={`text-[10px] font-black uppercase tracking-widest px-2 py-1 ${onAir ? "bg-red-600 text-white" : s.kind === "live" ? "text-red-400" : "text-slate-500"}`}>
                  {onAir ? "Al aire" : s.kind === "live" ? "En directo" : "Grabado"}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
