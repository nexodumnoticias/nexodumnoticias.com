import React from "react";
import { T } from "@/context/LanguageContext";
import { Link } from "react-router-dom";
import { CategoryBadge } from "@/components/NewsCard";
import SmartImage from "@/components/SmartImage";
import { formatDate, formatTime } from "@/lib/constants";

export const href = (a) => `/${a.category}/${a.slug}`;

export function Byline({ a, dark = false }) {
  return (
    <p className={`mt-2 text-[11px] uppercase tracking-[0.12em] ${dark ? "text-slate-400" : "text-slate-500"}`}>
      <span className={`font-bold ${dark ? "text-slate-200" : "text-slate-700"}`}>{a.author || "Redacción NEXODUM"}</span> · {formatDate(a.date)}
    </p>
  );
}

export function StoryTile({ a, size = "md", dark = false, image = true, testid }) {
  const t = { lg: "text-2xl md:text-[28px]", md: "text-lg md:text-xl", sm: "text-base" }[size];
  return (
    <Link to={href(a)} className="group block" data-testid={testid || `story-${a.slug}`}>
      {image && (
        <div className="overflow-hidden aspect-[16/10] mb-3">
          <SmartImage src={a.image} alt={a.image_alt || a.title} w={size === "lg" ? 960 : 640} sizes="(min-width: 1024px) 33vw, 100vw"
            className="w-full h-full object-cover group-hover:scale-[1.04] transition-transform duration-700" />
        </div>
      )}
      <CategoryBadge category={a.category} className="mb-2" />
      <h3 className={`font-serif font-bold leading-[1.18] ${t} ${dark ? "text-white group-hover:text-[#00D2FF]" : "text-nx-dark group-hover:text-nx-blue"} transition-colors line-clamp-4`}><T>{a.title}</T></h3>
      {size !== "sm" && a.subtitle && <p className={`mt-2 text-sm line-clamp-2 ${dark ? "text-slate-400" : "text-slate-600"}`}><T>{a.subtitle}</T></p>}
      <Byline a={a} dark={dark} />
    </Link>
  );
}

export function LatestList({ items = [], title = "Lo último" }) {
  return (
    <div data-testid="latest-list">
      <h2 className="flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.2em] text-nx-dark border-b-2 border-nx-dark pb-2 mb-1">
        <span className="nx-live-dot w-2 h-2 rounded-full bg-[#E50914]" /> <T>{title}</T>
      </h2>
      <ol>
        {items.map((a) => (
          <li key={a.id} className="border-b border-slate-200 last:border-0">
            <Link to={href(a)} className="group flex gap-3 py-3" data-testid={`latest-${a.slug}`}>
              <time className="text-[10px] font-bold text-nx-orange tabular-nums pt-1 w-14 shrink-0 whitespace-nowrap">{formatTime(a.date)}</time>
              <span className="font-serif font-semibold text-[15px] leading-snug text-nx-dark group-hover:text-nx-blue transition-colors line-clamp-3"><T>{a.title}</T></span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function BlockTitle({ title, to, color = "#FF6B35", subtitle, dark = false, testid }) {
  return (
    <div className={`flex items-end justify-between gap-4 border-t-[3px] pt-3 mb-6 ${dark ? "border-white/80" : "border-nx-dark"}`} data-testid={testid}>
      <div>
        <h2 className={`font-serif font-black text-2xl sm:text-3xl tracking-tight ${dark ? "text-white" : "text-nx-dark"}`}>
          <span className="inline-block w-2.5 h-2.5 mr-2.5 align-middle" style={{ background: color }} /><T>{title}</T>
        </h2>
        {subtitle && <p className={`mt-1 text-sm ${dark ? "text-slate-400" : "text-slate-500"}`}><T>{subtitle}</T></p>}
      </div>
      {to && (
        <Link to={to} className={`text-[11px] font-bold uppercase tracking-[0.18em] whitespace-nowrap transition-colors ${dark ? "text-slate-300 hover:text-[#00D2FF]" : "text-slate-500 hover:text-nx-orange"}`}
          data-testid={`${testid || "block"}-more`}><T>Ver todo →</T></Link>
      )}
    </div>
  );
}
