import React from "react";
import { Link } from "react-router-dom";
import { CategoryBadge } from "@/components/NewsCard";
import SmartImage from "@/components/SmartImage";
import AdSlot from "@/components/AdSlot";
import { StoryTile, LatestList, Byline, href } from "@/components/home/Story";

function Lead({ a }) {
  return (
    <Link to={href(a)} className="group block" data-testid="home-lead-story">
      <div className="overflow-hidden aspect-[16/10] mb-5 bg-slate-100">
        <SmartImage src={a.image} alt={a.image_alt || a.title} eager w={1280} sizes="(min-width: 1024px) 50vw, 100vw"
          className="w-full h-full object-cover group-hover:scale-[1.03] transition-transform duration-700" testid="home-lead-image" />
      </div>
      <div className="flex items-center gap-2 mb-3">
        <CategoryBadge category={a.category} />
        {a.breaking && <span className="text-[10px] font-black tracking-[0.18em] uppercase bg-[#E50914] text-white px-2 py-1">Último momento</span>}
      </div>
      <h1 className="font-serif font-black text-3xl sm:text-4xl lg:text-5xl leading-[1.08] tracking-tight text-nx-dark group-hover:text-nx-blue transition-colors">{a.title}</h1>
      {a.subtitle && <p className="mt-4 text-base md:text-lg text-slate-600 leading-relaxed">{a.subtitle}</p>}
      <Byline a={a} />
    </Link>
  );
}

export default function LeadSection({ hero, secondary = [], latest = [] }) {
  if (!hero) return null;
  const side = secondary.slice(0, 2);
  const below = secondary.slice(2, 5);
  return (
    <section className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 pt-6 md:pt-10 pb-10" data-testid="home-lead-section">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-0">
        <div className="lg:col-span-6 lg:pr-8"><Lead a={hero} /></div>
        <div className="lg:col-span-3 lg:px-8 lg:border-l border-slate-200 flex flex-col gap-8">
          {side.map((a) => <StoryTile key={a.id} a={a} size="md" />)}
        </div>
        <div className="lg:col-span-3 lg:pl-8 lg:border-l border-slate-200 flex flex-col gap-8">
          <LatestList items={latest.slice(0, 6)} />
          <AdSlot slot="sidebar_top" />
        </div>
      </div>
      {below.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-8 mt-10 pt-8 border-t border-slate-200">
          {below.map((a) => <StoryTile key={a.id} a={a} size="sm" />)}
        </div>
      )}
    </section>
  );
}
