import { useEffect, useState } from "react";
import api, { API } from "@/lib/api";

let cache = null;
let pending = null;

export function useAds() {
  const [ads, setAds] = useState(cache);
  useEffect(() => {
    if (cache) return;
    pending = pending || api.get("/ads").then((r) => r.data).catch(() => ({ slots: {}, adsense: { enabled: false }, house_ads: true }));
    pending.then((d) => { cache = d; setAds(d); });
  }, []);
  return ads;
}

export function pickBanner(list = []) {
  if (!list.length) return null;
  const total = list.reduce((s, b) => s + (b.weight || 1), 0);
  let r = Math.random() * total;
  for (const b of list) { r -= b.weight || 1; if (r <= 0) return b; }
  return list[0];
}

export const clickUrl = (b) => `${API}/ads/click/${b.id}`;

let adsenseLoaded = false;
export function loadAdSense(client) {
  if (adsenseLoaded || !client) return;
  adsenseLoaded = true;
  const s = document.createElement("script");
  s.async = true;
  s.src = `https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=${client}`;
  s.crossOrigin = "anonymous";
  document.head.appendChild(s);
}

export const SLOT_FORMATS = {
  leaderboard_top: { label: "Leaderboard superior", desktop: "970x90 / 728x90", mobile: "320x100", box: "h-[100px] md:h-[90px] max-w-[970px]" },
  sidebar_top: { label: "Robapáginas lateral", desktop: "300x250 / 300x600", mobile: "300x250", box: "h-[250px] max-w-[300px]" },
  mid_billboard: { label: "Billboard central", desktop: "970x250", mobile: "320x100", box: "h-[100px] md:h-[250px] max-w-[970px]" },
  in_feed: { label: "Banner entre noticias", desktop: "728x90", mobile: "300x250", box: "h-[250px] md:h-[90px] max-w-[728px]" },
  in_article: { label: "Dentro de la nota", desktop: "300x250", mobile: "300x250", box: "h-[250px] max-w-[300px]" },
};
