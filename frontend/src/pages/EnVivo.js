import React, { useEffect, useState } from "react";
import { T } from "@/context/LanguageContext";
import { Radio, Clock, Info } from "lucide-react";
import api from "@/lib/api";
import TvPlayer from "@/components/tv/TvPlayer";
import StateBadge from "@/components/tv/StateBadge";
import TvGrid from "@/components/tv/TvGrid";
import TvLibrary from "@/components/tv/TvLibrary";
import { useTvNow, useCountdown, fmtTime, fmtDay, GENRES } from "@/lib/tv";
import useSeo from "@/hooks/useSeo";

function NowInfo({ d }) {
  const title = d.channel || d.state === "live" || d.state === "breaking" ? d.signal?.title : d.video?.title;
  const origin = d.signal?.origin || d.video?.origin;
  return (
    <div className="mt-5" data-testid="tv-now-info">
      <div className="flex items-center gap-3 flex-wrap">
        <StateBadge state={d.state} label={d.label} />
        {d.continuity && <span className="text-[11px] uppercase tracking-widest text-slate-400"><T>Continuidad NEXODUM TV</T></span>}
      </div>
      {d.state === "breaking" && d.signal?.message && (
        <p className="mt-4 bg-red-600/15 border-l-4 border-red-600 text-red-100 px-4 py-3 text-sm" data-testid="tv-breaking-message"><T>{d.signal.message}</T></p>
      )}
      <h1 className="mt-4 font-serif font-black text-2xl sm:text-4xl text-white leading-tight" data-testid="tv-now-title">
        {title || "NEXODUM TV — Fuera del aire"}
      </h1>
      {origin && <p className="mt-2 text-sm text-slate-400" data-testid="tv-now-origin">Fuente original: <span className="text-slate-200">{origin}</span> · Retransmisión autorizada</p>}
    </div>
  );
}

function NextUp({ d }) {
  const { text } = useCountdown(d.next?.starts_at, d.skew);
  return (
    <aside className="bg-white/[0.03] border border-white/10 p-6" data-testid="tv-next-panel">
      <p className="flex items-center gap-2 text-[11px] uppercase tracking-[0.25em] text-nx-orange font-bold"><Clock size={14} /><T>A continuación</T></p>
      {d.next ? (<>
        <p className="mt-3 text-xl text-white font-semibold" data-testid="tv-next-title"><T>{d.next.title}</T></p>
        <p className="text-sm text-slate-400 capitalize">{fmtDay(d.next.starts_at)} · {fmtTime(d.next.starts_at)} h</p>
        <p className="mt-4 text-[11px] uppercase tracking-widest text-slate-500"><T>Comienza en</T></p>
        <p className="font-mono text-3xl text-white tabular-nums" data-testid="tv-next-countdown">{text}</p>
      </>) : <p className="mt-3 text-sm text-slate-400"><T>No hay programas próximos en grilla.</T></p>}
      {d.upcoming?.length > 1 && (
        <ul className="mt-6 space-y-3 border-t border-white/10 pt-5">
          {d.upcoming.slice(1, 5).map((u) => (
            <li key={u.slot_id + u.starts_at} className="flex gap-3 text-sm">
              <span className="font-mono text-slate-400 tabular-nums w-12">{fmtTime(u.starts_at)}</span>
              <span className="text-slate-200"><T>{u.title}</T></span>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}

function Programs() {
  const [items, setItems] = useState([]);
  useEffect(() => { api.get("/tv/programs").then((r) => setItems(r.data.items)).catch(() => {}); }, []);
  if (!items.length) return null;
  return (
    <section data-testid="tv-programs">
      <p className="text-[11px] uppercase tracking-[0.3em] text-nx-orange font-bold"><T>Producciones originales</T></p>
      <h2 className="font-serif font-black text-3xl text-white mt-1 mb-6"><T>Programas</T></h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-px bg-white/10">
        {items.map((p) => (
          <article key={p.id} className="bg-nx-dark p-6 hover:bg-white/[0.04] transition-colors" data-testid={`tv-program-${p.id}`}>
            <p className="text-[10px] uppercase tracking-widest text-nx-orange font-bold"><T>{GENRES[p.genre] || p.genre}</T></p>
            <h3 className="mt-2 text-white font-serif font-bold text-xl">{p.name}</h3>
            <p className="mt-2 text-sm text-slate-400"><T>{p.description}</T></p>
            {p.host && <p className="mt-3 text-xs text-slate-500">Conduce: {p.host}</p>}
          </article>
        ))}
      </div>
    </section>
  );
}

export default function EnVivo() {
  useSeo({ title: "NEXODUM TV — En vivo", description: "NEXODUM TV: señal en directo, programación y videoteca. Historias que nos conectan." });
  const { data } = useTvNow();
  const [failed, setFailed] = useState(false);
  const shown = data && failed ? { ...data, state: "off_air", label: "FUERA DEL AIRE", signal: null, video: null, continuity: false } : data;
  return (
    <div className="bg-nx-dark min-h-screen" data-testid="en-vivo-page">
      <div className="max-w-container mx-auto px-4 sm:px-6 lg:px-8 py-8 lg:py-12">
        <div className="flex items-center gap-3 mb-6">
          <Radio className="text-nx-orange" size={20} />
          <p className="text-white font-black tracking-[0.2em] text-sm">NEXODUM <span className="text-nx-orange">TV</span></p>
          <span className="text-slate-600">·</span>
          <p className="text-slate-400 text-sm"><T>Historias que nos conectan</T></p>
        </div>
        <div className="grid lg:grid-cols-12 gap-8">
          <div className="lg:col-span-8">
            <TvPlayer data={data} onFailChange={setFailed} />
            {shown && <NowInfo d={shown} />}
          </div>
          <div className="lg:col-span-4">{data && <NextUp d={data} />}
            <p className="mt-4 flex gap-2 text-xs text-slate-500"><Info size={14} className="shrink-0 mt-0.5" />
              Acceso libre, sin registro. El video comienza silenciado: activá el sonido desde el reproductor.</p>
          </div>
        </div>
        <div className="mt-20 space-y-20">
          <TvGrid nowIso={data?.server_now} />
          <Programs />
          <TvLibrary />
        </div>
      </div>
    </div>
  );
}
