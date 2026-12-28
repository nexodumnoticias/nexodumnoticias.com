import React, { useEffect, useState } from "react";
import { T } from "@/context/LanguageContext";
import { Link } from "react-router-dom";
import { Zap, Radio } from "lucide-react";
import api from "@/lib/api";

// Barra blanca: «Último momento» + titular + acceso EN VIVO (portada y nota)
export default function BreakingBar({ items }) {
  const [list, setList] = useState(items || null);
  const [i, setI] = useState(0);
  useEffect(() => { if (items) setList(items); }, [items]);
  useEffect(() => {
    if (items) return;
    api.get("/articles", { params: { limit: 8 } }).then((r) => {
      const all = r.data.items || [];
      const br = all.filter((a) => a.breaking);
      setList((br.length ? br : all).slice(0, 5));
    }).catch(() => setList([]));
  }, [items]);
  useEffect(() => {
    if (!list || list.length < 2) return undefined;
    const t = setInterval(() => setI((v) => (v + 1) % list.length), 6000);
    return () => clearInterval(t);
  }, [list]);
  const a = list && list.length ? list[i % list.length] : null;
  return (
    <div className="bg-white border-b border-gray-200" data-testid="breaking-ticker">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 py-2.5 flex items-center gap-3">
        <span className="shrink-0 inline-flex items-center gap-1.5 bg-[#D7141A] text-white font-black text-[10px] sm:text-[11px] tracking-[0.12em] uppercase px-2.5 py-1.5 rounded-[3px]">
          <Zap size={12} fill="currentColor" /> <T>Último momento</T>
        </span>
        {a ? (
          <Link key={a.id} to={`/${a.category}/${a.slug}`} data-testid="breaking-ticker-link"
            className="nx-fade-up hidden sm:block truncate text-sm font-semibold text-nx-dark hover:text-[#D7141A] transition-colors"><T>{a.title}</T></Link>
        ) : <span className="flex-1" />}
        <Link to="/en-vivo" data-testid="header-en-vivo-link"
          className="ml-auto shrink-0 inline-flex items-center gap-1.5 bg-[#D7141A] hover:bg-red-800 text-white px-3 py-1.5 rounded-[3px] text-[10px] sm:text-[12px] font-black tracking-[0.12em] transition-colors">
          <Radio size={14} /> <T>EN VIVO</T>
        </Link>
      </div>
      {a && (
        <Link to={`/${a.category}/${a.slug}`} data-testid="breaking-ticker-link-mobile"
          className="sm:hidden block px-4 pb-2.5 -mt-0.5 text-[13px] font-semibold leading-snug text-nx-dark line-clamp-2"><T>{a.title}</T></Link>
      )}
    </div>
  );
}
