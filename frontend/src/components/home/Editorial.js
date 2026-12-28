import React from "react";
import { T } from "@/context/LanguageContext";
import { Link } from "react-router-dom";
import SmartImage from "@/components/SmartImage";
import { CATEGORY_META } from "@/lib/constants";

export const RED = "#D7141A";
export const href = (a) => `/${a.category}/${a.slug}`;

export function timeAgo(iso) {
  if (!iso) return "";
  const m = Math.max(1, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (m < 60) return `Hace ${m} min`;
  const h = Math.round(m / 60);
  if (h < 24) return `Hace ${h} h`;
  const d = Math.round(h / 24);
  if (d < 7) return `Hace ${d} ${d === 1 ? "día" : "días"}`;
  return new Date(iso).toLocaleDateString("es-AR", { day: "numeric", month: "short" });
}

export function SectionHead({ title, to, testid }) {
  return (
    <div className="border-b border-gray-200 mb-4" data-testid={testid}>
      {to ? <Link to={to} className="inline-block text-[15px] md:text-base font-black uppercase tracking-[0.12em] text-nx-dark hover:text-[#D7141A] pb-2 border-b-[3px] border-[#D7141A] -mb-px"><T>{title}</T></Link>
        : <h2 className="inline-block text-[15px] md:text-base font-black uppercase tracking-[0.12em] text-nx-dark pb-2 border-b-[3px] border-[#D7141A] -mb-px"><T>{title}</T></h2>}
    </div>
  );
}

// Fila con miniatura: «Lo último» y listas móviles
export function ThumbRow({ a, meta = "ago", testid }) {
  const cat = CATEGORY_META[a.category]?.label;
  return (
    <Link to={href(a)} className="group flex gap-3.5 py-3.5 border-b border-gray-200 last:border-0" data-testid={testid}>
      <div className="w-[38%] max-w-[130px] shrink-0 aspect-[4/3] overflow-hidden bg-gray-100">
        <SmartImage src={a.image} alt={a.image_alt || a.title} w={320} sizes="130px" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />
      </div>
      <div className="min-w-0">
        {meta === "cat" && <p className="text-[10px] font-black uppercase tracking-[0.12em] mb-1" style={{ color: RED }}><T>{cat}</T></p>}
        <h3 className="font-serif font-bold text-[15px] md:text-base leading-snug text-nx-dark group-hover:text-[#D7141A] transition-colors line-clamp-3"><T>{a.title}</T></h3>
        {meta === "ago" && <p className="mt-1.5 text-[10px] font-bold uppercase tracking-[0.08em] text-gray-500"><T>{cat}</T> <span className="font-normal normal-case tracking-normal">· {timeAgo(a.published_at || a.date)}</span></p>}
      </div>
    </Link>
  );
}

export function ColumnStory({ a, testid }) {
  return (
    <Link to={href(a)} className="group block" data-testid={testid}>
      <div className="aspect-[16/10] overflow-hidden bg-gray-100 mb-3">
        <SmartImage src={a.image} alt={a.image_alt || a.title} w={640} sizes="(min-width: 768px) 33vw, 100vw" className="w-full h-full object-cover group-hover:scale-[1.04] transition-transform duration-700" />
      </div>
      <h3 className="font-serif font-bold text-xl leading-tight text-nx-dark group-hover:text-[#D7141A] transition-colors"><T>{a.title}</T></h3>
      {a.subtitle && <p className="mt-1.5 text-sm text-gray-600 leading-snug line-clamp-2"><T>{a.subtitle}</T></p>}
    </Link>
  );
}
