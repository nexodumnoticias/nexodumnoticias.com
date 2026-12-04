import React, { useEffect, useState } from "react";
import api from "@/lib/api";
import useSeo from "@/hooks/useSeo";
import AdSlot from "@/components/AdSlot";
import BreakingTicker from "@/components/home/BreakingTicker";
import LeadSection from "@/components/home/LeadSection";
import SectionBlock, { PairBlock } from "@/components/home/SectionBlock";
import TvBand from "@/components/home/TvBand";
import MostRead from "@/components/home/MostRead";
import { EspecialesBand, VocesBand, MultimediaBand, OpinionRow } from "@/components/home/Bands";

function Skeleton() {
  return (
    <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-10 animate-pulse" data-testid="home-skeleton">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-6 aspect-[16/10] bg-slate-100" />
        <div className="lg:col-span-3 space-y-6">{[1, 2].map((i) => <div key={i} className="h-56 bg-slate-100" />)}</div>
        <div className="lg:col-span-3 space-y-3">{[1, 2, 3, 4, 5].map((i) => <div key={i} className="h-12 bg-slate-100" />)}</div>
      </div>
    </div>
  );
}

const Ad = ({ slot, soft }) => (
  <div className={soft ? "bg-[#F8F9FA] py-6" : "py-6"}><div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8"><AdSlot slot={slot} /></div></div>
);

export default function Home() {
  const [data, setData] = useState(null);
  useSeo({ title: "Historias que nos conectan", description: "NEXODUM Noticias · Medio de comunicación independiente. Argentina, mundo, sociedad, culturas, historias, especiales y NEXODUM TV." });
  useEffect(() => { api.get("/home").then((r) => setData(r.data)).catch(() => setData({})); }, []);

  if (!data) return <Skeleton />;
  const { hero, secondary = [], latest = [], breaking = [] } = data;
  const argentina = (data.argentina || []).length ? data.argentina : data.actualidad || [];

  return (
    <div data-testid="home-page" className="bg-white">
      <BreakingTicker items={breaking.length ? breaking : latest.slice(0, 5)} />
      <Ad slot="leaderboard_top" soft />
      <LeadSection hero={hero} secondary={secondary} latest={latest} />
      <MostRead />
      <SectionBlock cat={(data.argentina || []).length ? "argentina" : "actualidad"} items={argentina} layout="split" />
      {(data.argentina || []).length > 0 && <SectionBlock cat="actualidad" items={data.actualidad || []} soft />}
      <TvBand />
      <PairBlock left="mundo" right="sociedad" data={data} />
      <Ad slot="mid_billboard" soft />
      <SectionBlock cat="culturas" items={data.culturas || []} />
      <SectionBlock cat="historias" items={data.historias || []} layout="split" soft />
      <EspecialesBand items={(data.investiga || []).length ? data.investiga : data.especiales || []} />
      <VocesBand items={(data.voces || []).length ? data.voces : (data.historias || []).slice(0, 3)} />
      <MultimediaBand items={data.multimedia || []} />
      <OpinionRow items={data.opinion || []} />
      <Ad slot="in_feed" />
    </div>
  );
}
