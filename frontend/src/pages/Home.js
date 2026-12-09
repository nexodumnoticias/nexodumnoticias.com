import React, { useEffect, useState } from "react";
import api from "@/lib/api";
import useSeo from "@/hooks/useSeo";
import AdSlot from "@/components/AdSlot";
import BreakingBar from "@/components/home/BreakingBar";
import { LeadEditorial, TriColumns, TvBanner } from "@/components/home/EditorialHome";
import SectionBlock, { PairBlock } from "@/components/home/SectionBlock";
import { EspecialesBand, MultimediaBand, OpinionRow } from "@/components/home/Bands";

function Skeleton() {
  return (
    <div className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8 py-10 animate-pulse" data-testid="home-skeleton">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 space-y-4"><div className="h-28 bg-gray-100" /><div className="aspect-[16/9] bg-gray-100" /></div>
        <div className="space-y-3">{[1, 2, 3, 4].map((i) => <div key={i} className="h-24 bg-gray-100" />)}</div>
      </div>
    </div>
  );
}

export default function Home() {
  const [data, setData] = useState(null);
  useSeo({ title: "Historias que nos conectan", description: "NEXODUM Noticias · Medio de comunicación independiente. Argentina, mundo, sociedad, culturas, historias, especiales y NEXODUM TV." });
  useEffect(() => { api.get("/home").then((r) => setData(r.data)).catch(() => setData({})); }, []);

  const breaking = data ? ((data.breaking || []).length ? data.breaking : (data.latest || []).slice(0, 5)) : undefined;
  return (
    <div data-testid="home-page" className="bg-white">
      <BreakingBar items={breaking} />
      {!data ? <Skeleton /> : (
        <>
          <LeadEditorial hero={[data.hero, ...(data.secondary || []), ...(data.latest || [])].find((a) => a && a.image) || data.hero} latest={data.latest || []} />
          <TriColumns argCat={(data.argentina || []).length ? "argentina" : "actualidad"} argentina={(data.argentina || []).length ? data.argentina : data.actualidad || []} mundo={data.mundo || []} />
          <TvBanner />
          <div className="bg-[#F8F9FA] py-6"><div className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8"><AdSlot slot="leaderboard_top" /></div></div>
          <SectionBlock cat="actualidad" items={data.actualidad || []} layout="split" />
          <PairBlock left="sociedad" right="culturas" data={data} />
          <SectionBlock cat="historias" items={data.historias || []} soft />
          <EspecialesBand items={(data.investiga || []).length ? data.investiga : data.especiales || []} />
          <MultimediaBand items={data.multimedia || []} />
          <OpinionRow items={data.opinion || []} />
          <div className="py-6"><div className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8"><AdSlot slot="mid_billboard" /></div></div>
        </>
      )}
    </div>
  );
}
