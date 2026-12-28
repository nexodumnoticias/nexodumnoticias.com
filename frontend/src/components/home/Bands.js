import React from "react";
import { T } from "@/context/LanguageContext";
import { Link } from "react-router-dom";
import { PlayCircle } from "lucide-react";
import SmartImage from "@/components/SmartImage";
import HomeMedia from "@/components/home/HomeMedia";
import { BlockTitle, href } from "@/components/home/Story";
import { formatDate } from "@/lib/constants";

function Overlay({ a, label, color, big, testid, h }) {
  return (
    <Link to={href(a)} data-testid={testid} className={`group relative block overflow-hidden ${h}`}>
      <HomeMedia item={a} frame="absolute inset-0" w={big ? 1280 : 640} sizes={big ? "(min-width: 1024px) 50vw, 100vw" : "(min-width: 1024px) 25vw, 100vw"}
        className="w-full h-full object-cover group-hover:scale-[1.04] transition-transform duration-700" />
      <div className="absolute inset-0 bg-gradient-to-t from-black/95 via-black/40 to-transparent" />
      <div className="absolute bottom-0 p-5 md:p-6 text-white">
        <span className="text-[10px] font-black tracking-[0.2em] uppercase px-2 py-1" style={{ background: color }}><T>{label}</T></span>
        <h3 className={`font-serif font-bold mt-3 leading-tight group-hover:text-[#00D2FF] transition-colors ${big ? "text-2xl md:text-3xl" : "text-lg"}`}><T>{a.title}</T></h3>
      </div>
    </Link>
  );
}

export function EspecialesBand({ items = [] }) {
  if (!items.length) return null;
  return (
    <section className="bg-nx-black py-16" data-testid="home-especiales-band">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
        <BlockTitle dark title="Especiales · NEXODUM Investiga" to="/especiales" color="#D4AF37" testid="home-block-especiales"
          subtitle="Informes, investigaciones, derechos humanos y trabajos periodísticos especiales." />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {items[0] && <Overlay a={items[0]} big label="Investigación" color="#B8962E" testid={`investiga-${items[0].slug}`} h="min-h-[340px] lg:h-full" />}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
            {items.slice(1, 5).map((a) => <Overlay key={a.id} a={a} label="Especial" color="#E6007A" testid={`investiga-${a.slug}`} h="h-56" />)}
          </div>
        </div>
      </div>
    </section>
  );
}

export function VocesBand({ items = [] }) {
  if (!items.length) return null;
  return (
    <section className="py-14" data-testid="home-voces-band">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
        <BlockTitle title="Voces y comunidades" color="#8A2BE2" testid="home-block-voces"
          subtitle="Testimonios de comunidades, colectividades, especialistas y referentes culturales y sociales." />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {items.slice(0, 3).map((a) => <Overlay key={a.id} a={a} label="Testimonio" color="#8A2BE2" testid={`voces-${a.slug}`} h="h-72" />)}
        </div>
      </div>
    </section>
  );
}

export function MultimediaBand({ items = [] }) {
  if (!items.length) return null;
  return (
    <section className="bg-nx-dark py-16" data-testid="home-multimedia-band">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
        <BlockTitle dark title="NEXODUM Multimedia" to="/multimedia" color="#00D2FF" testid="home-block-multimedia"
          subtitle="Videos, entrevistas, podcasts, documentales y transmisiones." />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {items.slice(0, 4).map((a) => (
            <Link key={a.id} to={href(a)} data-testid={`multimedia-${a.slug}`} className="group">
              <HomeMedia item={a} frame="relative overflow-hidden aspect-video mb-3 border border-white/10"
                w={640} sizes="(min-width: 1024px) 25vw, 50vw" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                <div className="absolute inset-0 bg-black/30 group-hover:bg-black/10 transition-colors flex items-center justify-center">
                  <PlayCircle size={46} className="text-white/90 group-hover:text-[#00D2FF] transition-colors" strokeWidth={1.2} />
                </div>
              </HomeMedia>
              <h3 className="font-serif font-bold text-base leading-snug text-white group-hover:text-[#00D2FF] transition-colors line-clamp-2"><T>{a.title}</T></h3>
              <p className="text-xs text-slate-400 mt-1">{formatDate(a.date)}</p>
            </Link>
          ))}
        </div>
      </div>
    </section>
  );
}

export function OpinionRow({ items = [] }) {
  if (!items.length) return null;
  return (
    <section className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-14" data-testid="home-opinion">
      <BlockTitle title="Opinión" to="/opinion" color="#0055FF" testid="home-block-opinion" />
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
        {items.slice(0, 4).map((a) => (
          <Link key={a.id} to={href(a)} data-testid={`opinion-home-${a.slug}`} className="group border-l-2 border-nx-blue pl-4">
            <div className="flex items-center gap-2.5 mb-3">
              {a.author_avatar && <SmartImage src={a.author_avatar} alt={a.author} w={320} sizes="36px" className="w-9 h-9 rounded-full object-cover" />}
              <div>
                <p className="text-xs font-bold text-nx-dark leading-tight">{a.author}</p>
                <p className="text-[10px] uppercase tracking-wider text-nx-blue"><T>Opinión</T></p>
              </div>
            </div>
            <h3 className="font-serif font-bold text-lg leading-snug text-nx-dark group-hover:text-nx-blue transition-colors italic"><T>{a.title}</T></h3>
          </Link>
        ))}
      </div>
    </section>
  );
}
