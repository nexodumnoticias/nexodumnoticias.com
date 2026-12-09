import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { TrendingUp } from "lucide-react";
import api from "@/lib/api";
import { CATEGORY_META } from "@/lib/constants";
import { href } from "@/components/home/Story";
import SmartImage from "@/components/SmartImage";

const fmtViews = (n) => `${n.toLocaleString("es-AR")} ${n === 1 ? "lectura" : "lecturas"}`;

export default function MostRead() {
  const [items, setItems] = useState([]);
  useEffect(() => { api.get("/most-read", { params: { days: 7, limit: 5 } }).then((r) => setItems(r.data.items || [])).catch(() => setItems([])); }, []);
  if (!items.length) return null;
  return (
    <section className="border-y border-slate-200 bg-[#F8F9FA]" data-testid="home-most-read">
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <h2 className="flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.2em] text-nx-dark mb-6">
          <TrendingUp size={15} className="text-[#D4AF37]" /> Lo más leído <span className="font-medium text-slate-400 normal-case tracking-normal">· últimos 7 días</span>
        </h2>
        <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-6">
          {items.map((a, i) => (
            <li key={a.id}>
              <Link to={href(a)} className="group block" data-testid={`most-read-${i + 1}`}>
                <div className="relative overflow-hidden aspect-[16/10] mb-3">
                  <SmartImage src={a.image} alt={a.image_alt || a.title} w={480} sizes="(min-width: 1024px) 20vw, (min-width: 640px) 50vw, 100vw"
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />
                  <span className="absolute top-0 left-0 bg-nx-dark text-[#D4AF37] font-serif font-black text-2xl w-10 h-10 flex items-center justify-center tabular-nums">{i + 1}</span>
                </div>
                <span className="block">
                  <span className="block text-[10px] font-bold uppercase tracking-[0.16em] mb-1" style={{ color: CATEGORY_META[a.category]?.color }}>{CATEGORY_META[a.category]?.label}</span>
                  <span className="font-serif font-bold text-[15px] leading-snug text-nx-dark group-hover:text-nx-blue transition-colors line-clamp-3">{a.title}</span>
                  <span className="block mt-1.5 text-[11px] text-slate-500 tabular-nums" data-testid={`most-read-views-${i + 1}`}>{fmtViews(a.views)}</span>
                </span>
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
