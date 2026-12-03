import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Zap } from "lucide-react";

export default function BreakingTicker({ items = [] }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    if (items.length < 2) return undefined;
    const t = setInterval(() => setI((v) => (v + 1) % items.length), 6000);
    return () => clearInterval(t);
  }, [items.length]);
  if (!items.length) return null;
  const a = items[i % items.length];
  return (
    <div className="bg-nx-black border-b border-white/10" data-testid="breaking-ticker">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 h-11 flex items-center gap-3 overflow-hidden">
        <span className="shrink-0 inline-flex items-center gap-1.5 bg-[#E50914] text-white font-black text-[10px] tracking-[0.18em] uppercase px-2.5 py-1">
          <Zap size={12} fill="currentColor" /> Último momento
        </span>
        <Link key={a.id} to={`/${a.category}/${a.slug}`} data-testid="breaking-ticker-link"
          className="nx-fade-up truncate text-sm text-slate-200 hover:text-white transition-colors">
          {a.title}
        </Link>
        {items.length > 1 && (
          <div className="ml-auto hidden md:flex gap-1.5 shrink-0">
            {items.map((x, k) => (
              <button key={x.id} onClick={() => setI(k)} aria-label={`Titular ${k + 1}`} data-testid={`breaking-dot-${k}`}
                className={`h-1.5 rounded-full transition-all ${k === i % items.length ? "w-5 bg-[#00D2FF]" : "w-1.5 bg-white/25"}`} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
