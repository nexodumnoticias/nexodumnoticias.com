import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Play, Radio, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { useTvNow, youtubeThumb, fmtTime, fmtDuration } from "@/lib/tv";
import StateBadge from "@/components/tv/StateBadge";
import SmartImage from "@/components/SmartImage";
import { LogoMark } from "@/components/Logo";

function VideoCard({ v }) {
  const thumb = v.thumbnail || (v.source_type === "youtube" ? youtubeThumb(v.url) : "");
  return (
    <Link to="/en-vivo" className="group block" data-testid={`home-tv-video-${v.id}`}>
      <div className="relative aspect-video overflow-hidden bg-nx-black border border-white/10">
        <SmartImage src={thumb} alt={v.title} w={480} sizes="(min-width: 1024px) 20vw, 50vw" className="w-full h-full object-cover opacity-90 group-hover:scale-105 transition-transform duration-500" />
        <span className="absolute inset-0 flex items-center justify-center">
          <span className="w-11 h-11 rounded-full bg-black/60 border border-white/30 flex items-center justify-center group-hover:bg-[#E6007A] transition-colors"><Play size={18} className="text-white ml-0.5" fill="currentColor" /></span>
        </span>
        {v.duration_sec > 0 && <span className="absolute bottom-2 right-2 bg-black/75 text-white text-[10px] px-1.5 py-0.5 tabular-nums">{fmtDuration(v.duration_sec)}</span>}
      </div>
      <h3 className="mt-2.5 font-serif font-bold text-white text-[15px] leading-snug group-hover:text-[#00D2FF] transition-colors line-clamp-2">{v.title}</h3>
    </Link>
  );
}

export default function TvBand() {
  const { data } = useTvNow(60000);
  const [videos, setVideos] = useState([]);
  useEffect(() => { api.get("/tv/videos").then((r) => setVideos((r.data.items || []).slice(0, 4))).catch(() => setVideos([])); }, []);
  const cur = data?.video || data?.live || data?.breaking;
  return (
    <section className="bg-nx-dark text-white relative overflow-hidden" data-testid="home-tv-band">
      <div className="absolute inset-x-0 top-0 h-[3px]" style={{ background: "linear-gradient(90deg,#00D2FF,#E6007A,#D4AF37)" }} />
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-14 grid grid-cols-1 lg:grid-cols-12 gap-10">
        <div className="lg:col-span-5">
          <div className="flex items-center gap-3 mb-5"><LogoMark size={38} /><div>
            <p className="font-black tracking-[0.2em] text-sm">NEXODUM <span className="text-[#E6007A]">TV</span></p>
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Una nueva manera de estar</p></div></div>
          <StateBadge state={data?.state || "off_air"} label={data?.label} />
          <h2 className="mt-5 font-serif font-black text-3xl md:text-4xl leading-tight" data-testid="home-tv-now-title">
            {cur?.title || (data?.state === "off_air" ? "Fuera del aire" : "Señal NEXODUM TV")}
          </h2>
          {data?.next && (
            <p className="mt-3 text-sm text-slate-300" data-testid="home-tv-next"><span className="text-[#00D2FF] font-bold uppercase tracking-wider text-[11px] mr-2">A continuación</span>
              {fmtTime(data.next.starts_at)} · {data.next.title}</p>
          )}
          <Link to="/en-vivo" data-testid="home-tv-watch-btn"
            className="mt-7 inline-flex items-center gap-2 bg-[#E50914] hover:bg-red-700 px-5 py-3 text-xs font-black tracking-[0.18em] uppercase transition-colors">
            <Radio size={15} /> Ver la señal completa <ArrowRight size={15} />
          </Link>
        </div>
        <div className="lg:col-span-7">
          <p className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-400 border-b border-white/10 pb-2 mb-5">Videoteca y programas</p>
          {videos.length ? (
            <div className="grid grid-cols-2 gap-5">{videos.map((v) => <VideoCard key={v.id} v={v} />)}</div>
          ) : <p className="text-sm text-slate-400" data-testid="home-tv-empty">Pronto, nuevas producciones de NEXODUM TV.</p>}
        </div>
      </div>
    </section>
  );
}
