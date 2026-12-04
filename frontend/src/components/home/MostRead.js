import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { TrendingUp } from "lucide-react";
import api from "@/lib/api";
import { CATEGORY_META } from "@/lib/constants";
import { href } from "@/components/home/Story";

export default function MostRead() {
  const [items, setItems] = useState([]);
  useEffect(() => { api.get("/most-read", { params: { days: 7, limit: 5 } }).then((r) => setItems(r.data.items || [])).catch(() => setItems([])); }, []);
  if (items.length < 3) return null;
  return (
    <section className="border-y border-slate-200 bg-[#F8F9FA]" data-testid="home-most-read">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <h2 className="flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.2em] text-nx-dark mb-6">
          <TrendingUp size={15} className="text-[#D4AF37]" /> Lo más leído <span className="font-medium text-slate-400 normal-case tracking-normal">· últimos 7 días</span>
        </h2>
        <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6 lg:gap-0">
          {items.map((a, i) => (
            <li key={a.id} className={`lg:px-6 ${i ? "lg:border-l border-slate-200" : "lg:pl-0"}`}>
              <Link to={href(a)} className="group flex gap-4" data-testid={`most-read-${i + 1}`}>
                <span className="font-serif font-black text-5xl leading-none text-[#D4AF37]/80 group-hover:text-nx-orange transition-colors tabular-nums">{i + 1}</span>
                <span>
                  <span className="block text-[10px] font-bold uppercase tracking-[0.16em] mb-1" style={{ color: CATEGORY_META[a.category]?.color }}>{CATEGORY_META[a.category]?.label}</span>
                  <span className="font-serif font-bold text-[15px] leading-snug text-nx-dark group-hover:text-nx-blue transition-colors line-clamp-3">{a.title}</span>
                </span>
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
