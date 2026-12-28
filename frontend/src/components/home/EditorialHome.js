import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Play, Radio } from "lucide-react";
import api from "@/lib/api";
import { useTvNow, youtubeThumb } from "@/lib/tv";
import SmartImage from "@/components/SmartImage";
import { LogoMark } from "@/components/Logo";
import { T } from "@/context/LanguageContext";
import { CATEGORY_META } from "@/lib/constants";
import { ThumbRow, ColumnStory, SectionHead, href, RED } from "@/components/home/Editorial";

export function LeadEditorial({ hero, latest = [] }) {
  if (!hero) return null;
  const side = latest.filter((a) => a.id !== hero.id).slice(0, 4);
  return (
    <section className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 pt-5 md:pt-8 pb-8" data-testid="home-lead-section">
      <div className="flex items-center gap-3 mb-4 text-xs font-black uppercase tracking-widest text-[#16749b]">
        <span className="w-6 h-[3px] bg-[#f2843d]" /><T>En portada</T><span className="flex-1 h-px bg-gray-200" />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-6">
        <Link to={href(hero)} className="group nx-lead-card" data-testid="home-lead-story">
          <div className="nx-lead-image"><SmartImage src={hero.image} alt={hero.image_alt || hero.title} eager w={1280} sizes="(min-width: 1024px) 66vw, 100vw"
            className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform duration-700" testid="home-lead-image" /></div>
          <div className="nx-lead-copy">
            <span className="nx-lead-category"><T>{CATEGORY_META[hero.category]?.label || "Noticias"}</T></span>
            <h1><T>{hero.title}</T></h1>
            {hero.subtitle && <p><T>{hero.subtitle}</T></p>}
          </div>
        </Link>
        <aside className="nx-lead-aside" data-testid="latest-list">
          <h2><T>Lo último</T></h2>
          {side.map((a) => <ThumbRow key={a.id} a={a} testid={`latest-${a.slug}`} />)}
        </aside>
      </div>
    </section>
  );
}

function MostReadList() {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/most-read", { params: { days: 7, limit: 5 } }).then((r) => setItems(r.data.items || [])).catch(() => setItems([])); }, []);
  return (
    <div data-testid="home-most-read">
      <SectionHead title="Lo más leído" testid="home-block-most-read" />
      {items && !items.length && <p className="text-sm text-gray-500" data-testid="most-read-empty"><T>Todavía no hay lecturas registradas en los últimos 7 días.</T></p>}
      <ol>
        {(items || []).map((a, i) => (
          <li key={a.id} className="border-b border-gray-200 last:border-0">
            <Link to={href(a)} className="group flex gap-4 py-3" data-testid={`most-read-${i + 1}`}>
              <span className="font-serif font-black text-2xl leading-none w-5 shrink-0" style={{ color: RED }}>{i + 1}</span>
              <span>
                <span className="block text-[15px] md:text-base font-semibold leading-snug text-nx-dark group-hover:text-[#D7141A] transition-colors"><T>{a.title}</T></span>
                <span className="block mt-1 text-[11px] text-gray-500" data-testid={`most-read-views-${i + 1}`}>{a.views.toLocaleString("es-AR")} <T>{a.views === 1 ? "lectura" : "lecturas"}</T></span>
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}

function CatColumn({ cat, title, items = [] }) {
  if (!items.length) return null;
  return (
    <div data-testid={`home-section-${cat}`}>
      <SectionHead title={title} to={`/${cat}`} testid={`home-block-${cat}`} />
      <div className="hidden md:block"><ColumnStory a={items.find((x) => x.image) || items[0]} testid={`col-${cat}-${items[0].slug}`} /></div>
      <div className="md:hidden">{items.slice(0, 2).map((a) => <ThumbRow key={a.id} a={a} meta="cat" testid={`col-m-${a.slug}`} />)}</div>
    </div>
  );
}

export function TriColumns({ argentina = [], mundo = [], argCat = "argentina" }) {
  return (
    <section className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 pb-8">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-0 pt-6 border-t border-gray-200 md:[&>*]:px-6 md:[&>*:first-child]:pl-0 md:[&>*:last-child]:pr-0 md:[&>*+*]:border-l md:[&>*+*]:border-gray-200">
        <CatColumn cat={argCat} title="Argentina" items={argentina} />
        <CatColumn cat="mundo" title="Mundo" items={mundo} />
        <MostReadList />
      </div>
    </section>
  );
}

export function TvBanner() {
  const { data } = useTvNow(60000);
  const [video, setVideo] = useState(null);
  useEffect(() => { api.get("/tv/videos").then((r) => setVideo((r.data.items || [])[0] || null)).catch(() => {}); }, []);
  const cur = data?.video || data?.live || data?.breaking;
  const live = data?.state === "live" || data?.state === "breaking";
  const thumb = cur?.thumbnail || video?.thumbnail || (video?.source_type === "youtube" ? youtubeThumb(video.url) : "");
  const title = cur?.title || video?.title || "Señal NEXODUM TV";
  return (
    <section className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 pb-12" data-testid="home-tv-band">
      <Link to="/en-vivo" className="group grid grid-cols-1 md:grid-cols-[1fr_1.15fr_1fr] items-center gap-5 md:gap-8 bg-nx-dark text-white p-5 md:p-6" data-testid="home-tv-watch-btn">
        <div className="flex items-center gap-4 md:pr-8 md:border-r border-white/15">
          <LogoMark size={46} />
          <div>
            <p className="font-black text-2xl md:text-3xl tracking-tight">NEXODUM <span style={{ color: RED }}>TV</span></p>
            <p className="text-sm text-slate-300 leading-snug"><T>Análisis, entrevistas y coberturas especiales en vivo.</T></p>
          </div>
        </div>
        <div className="relative aspect-video overflow-hidden bg-nx-black">
          <SmartImage src={thumb} alt={title} w={640} sizes="(min-width: 768px) 33vw, 100vw" className="w-full h-full object-cover opacity-90 group-hover:scale-105 transition-transform duration-500" />
          <span className="absolute inset-0 flex items-center justify-center">
            <span className="w-12 h-12 rounded-full border-2 border-white/80 bg-black/40 flex items-center justify-center group-hover:bg-[#D7141A] transition-colors"><Play size={20} className="ml-0.5" fill="currentColor" /></span>
          </span>
        </div>
        <div>
          <span className="inline-flex items-center gap-1.5 text-[11px] font-black tracking-[0.12em] px-2.5 py-1 rounded-[3px]" style={{ background: live ? RED : "rgba(255,255,255,.12)" }} data-testid="home-tv-state">
            <Radio size={13} /> <T>{live ? "EN VIVO" : data?.state === "off_air" ? "FUERA DEL AIRE" : "PROGRAMACIÓN GRABADA"}</T>
          </span>
          <h3 className="mt-3 font-serif font-bold text-xl md:text-2xl leading-tight group-hover:text-[#00D2FF] transition-colors" data-testid="home-tv-now-title"><T>{title}</T></h3>
        </div>
      </Link>
    </section>
  );
}
