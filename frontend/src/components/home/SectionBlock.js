import React from "react";
import { BlockTitle, StoryTile } from "@/components/home/Story";
import { CATEGORY_META } from "@/lib/constants";

// Bloque editorial: principal + columnas. layout "split" (60/40) o "grid"
export default function SectionBlock({ cat, items = [], layout = "grid", soft = false }) {
  if (!items.length) return null;
  const meta = CATEGORY_META[cat];
  const [first, ...rest] = items;
  return (
    <section className={soft ? "bg-[#F8F9FA] py-12" : "py-12"} data-testid={`home-section-${cat}`}>
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
        <BlockTitle title={meta.label} to={`/${cat}`} color={meta.color} subtitle={meta.tagline} testid={`home-block-${cat}`} />
        {layout === "split" ? (
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
            <div className="lg:col-span-3"><StoryTile a={first} size="lg" /></div>
            <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-6 lg:border-l lg:pl-8 border-slate-200">
              {rest.slice(0, 3).map((a) => <StoryTile key={a.id} a={a} size="sm" image={false} />)}
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
            {items.slice(0, 4).map((a, i) => <StoryTile key={a.id} a={a} size={i === 0 ? "md" : "sm"} />)}
          </div>
        )}
      </div>
    </section>
  );
}

export function PairBlock({ left, right, data }) {
  const L = data[left] || [];
  const R = data[right] || [];
  if (!L.length && !R.length) return null;
  const ml = CATEGORY_META[left];
  const mr = CATEGORY_META[right];
  return (
    <section className="py-12" data-testid={`home-pair-${left}-${right}`}>
      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-5 gap-10">
        <div className="lg:col-span-3">
          <BlockTitle title={ml.label} to={`/${left}`} color={ml.color} subtitle={ml.tagline} testid={`home-block-${left}`} />
          {L[0] && <StoryTile a={L[0]} size="lg" />}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mt-8">{L.slice(1, 3).map((a) => <StoryTile key={a.id} a={a} size="sm" image={false} />)}</div>
        </div>
        <div className="lg:col-span-2">
          <BlockTitle title={mr.label} to={`/${right}`} color={mr.color} subtitle={mr.tagline} testid={`home-block-${right}`} />
          <div className="flex flex-col gap-7">{R.slice(0, 3).map((a, i) => <StoryTile key={a.id} a={a} size="sm" image={i === 0} />)}</div>
        </div>
      </div>
    </section>
  );
}
