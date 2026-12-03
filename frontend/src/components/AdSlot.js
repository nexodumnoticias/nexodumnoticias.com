import React, { useEffect, useMemo, useRef } from "react";
import { Link } from "react-router-dom";
import { Megaphone } from "lucide-react";
import { useAds, pickBanner, clickUrl, loadAdSense, SLOT_FORMATS } from "@/lib/ads";
import { imgSrc } from "@/lib/img";

function AdSenseUnit({ client, slotId }) {
  const ref = useRef(null);
  useEffect(() => {
    loadAdSense(client);
    try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) { /* bloqueador de anuncios */ }
  }, [client, slotId]);
  return <ins ref={ref} className="adsbygoogle block w-full h-full" data-ad-client={client} data-ad-slot={slotId} data-ad-format="auto" data-full-width-responsive="true" />;
}

function HouseAd({ slot, dark }) {
  const tall = slot === "sidebar_top" || slot === "in_article";
  return (
    <Link to="/anuncia" data-testid={`ad-house-${slot}`}
      className={`group w-full h-full flex ${tall ? "flex-col justify-center text-center" : "items-center justify-between"} gap-3 px-5 border transition-colors ${dark ? "border-white/10 bg-white/[0.03] hover:border-[#D4AF37]/60" : "border-slate-200 bg-[#F8F9FA] hover:border-[#D4AF37]"}`}>
      <div className={`flex ${tall ? "flex-col items-center" : "items-center"} gap-3`}>
        <Megaphone size={tall ? 28 : 20} className="text-[#D4AF37] shrink-0" strokeWidth={1.6} />
        <div>
          <p className={`font-serif font-bold ${tall ? "text-xl" : "text-sm md:text-lg"} ${dark ? "text-white" : "text-nx-dark"}`}>Tu marca, en NEXODUM</p>
          <p className={`${tall ? "" : "hidden md:block"} text-xs ${dark ? "text-slate-400" : "text-slate-500"}`}>Conectá con una audiencia informada y comprometida.</p>
        </div>
      </div>
      <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#B8962E] group-hover:text-nx-orange whitespace-nowrap">Anunciá aquí →</span>
    </Link>
  );
}

export default function AdSlot({ slot, className = "", dark = false }) {
  const ads = useAds();
  const fmt = SLOT_FORMATS[slot];
  const banner = useMemo(() => (ads ? pickBanner(ads.slots?.[slot]) : null), [ads, slot]);
  if (!ads || !fmt) return null;
  const adsenseSlot = ads.adsense?.enabled && ads.adsense.slots?.[slot];
  if (!banner && !adsenseSlot && !ads.house_ads) return null;
  return (
    <aside className={`mx-auto w-full ${className}`} aria-label="Publicidad" data-testid={`ad-slot-${slot}`}>
      <p className={`text-[10px] uppercase tracking-[0.2em] mb-1.5 ${dark ? "text-slate-500" : "text-slate-400"} text-center`}>Publicidad</p>
      <div className={`mx-auto w-full ${banner || adsenseSlot ? fmt.box : `${fmt.box.replace(/h-\[[^\]]+\]|md:h-\[[^\]]+\]/g, "")} ${slot === "sidebar_top" || slot === "in_article" ? "h-[200px]" : "h-[84px]"}`} overflow-hidden`}>
        {banner ? (
          <a href={banner.link ? clickUrl(banner) : undefined} target="_blank" rel="sponsored noopener" data-testid={`ad-banner-${slot}`} className="block w-full h-full">
            <picture>
              {banner.image_mobile && <source media="(max-width: 767px)" srcSet={imgSrc(banner.image_mobile, 640)} />}
              <img src={imgSrc(banner.image, 1280)} alt={banner.alt || banner.advertiser} loading="lazy" className="w-full h-full object-contain" />
            </picture>
          </a>
        ) : adsenseSlot ? <AdSenseUnit client={ads.adsense.client} slotId={adsenseSlot} /> : <HouseAd slot={slot} dark={dark} />}
      </div>
    </aside>
  );
}
