import React, { useEffect, useState } from "react";
import SmartImage from "@/components/SmartImage";
import { Play } from "lucide-react";
import api from "@/lib/api";
import { YouTubeFrame } from "@/components/tv/TvPlayer";
import { GENRES, fmtDuration, youtubeThumb, youtubeSrc, mediaSrc } from "@/lib/tv";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "@/components/ui/dialog";

function VodPlayer({ v }) {
  if (v.source_type === "file")
    return <video src={mediaSrc(v.url)} controls autoPlay playsInline className="w-full h-full bg-black" data-testid="tv-vod-file" />;
  return <YouTubeFrame src={youtubeSrc(v.url).replace("mute=1", "mute=0")} title={v.title} testid="tv-vod-youtube" />;
}

export default function TvLibrary() {
  const [items, setItems] = useState([]);
  const [genre, setGenre] = useState("");
  const [open, setOpen] = useState(null);
  useEffect(() => {
    api.get("/tv/videos", { params: genre ? { genre } : {} }).then((r) => setItems(r.data.items)).catch(() => {});
  }, [genre]);

  return (
    <section data-testid="tv-library">
      <p className="text-[11px] uppercase tracking-[0.3em] text-nx-orange font-bold">A la carta</p>
      <h2 className="font-serif font-black text-3xl text-white mt-1 mb-5">Videoteca</h2>
      <div className="flex gap-2 flex-wrap mb-6">
        {[["", "Todo"], ...Object.entries(GENRES)].map(([k, l]) => (
          <button key={k || "all"} onClick={() => setGenre(k)} data-testid={`tv-library-filter-${k || "all"}`}
            className={`px-3 py-1.5 text-xs font-semibold rounded-full transition-colors ${genre === k ? "bg-white text-nx-dark" : "bg-white/5 text-slate-300 hover:bg-white/10"}`}>{l}</button>
        ))}
      </div>
      {items.length === 0 ? (
        <p className="text-sm text-slate-500 py-10 border border-dashed border-white/10 text-center" data-testid="tv-library-empty">Pronto vas a encontrar acá las producciones de NEXODUM TV.</p>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {items.map((v) => {
            const thumb = mediaSrc(v.thumbnail) || youtubeThumb(v.url);
            return (
              <button key={v.id} onClick={() => setOpen(v)} className="group text-left" data-testid={`tv-library-item-${v.id}`}>
                <div className="relative aspect-video bg-white/5 overflow-hidden">
                  {thumb && <SmartImage src={thumb} alt={v.title} w={640} sizes="(min-width: 1024px) 25vw, 50vw" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />}
                  <span className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity bg-black/40">
                    <Play className="text-white" size={40} fill="white" />
                  </span>
                  <span className="absolute bottom-2 right-2 bg-black/80 text-white text-[10px] font-mono px-1.5 py-0.5">{fmtDuration(v.duration_sec)}</span>
                </div>
                <p className="mt-3 text-[10px] uppercase tracking-widest text-nx-orange font-bold">{GENRES[v.genre] || v.genre}</p>
                <p className="text-white font-semibold leading-snug group-hover:text-nx-orange transition-colors">{v.title}</p>
                {v.origin && <p className="text-xs text-slate-500 mt-1">Fuente original: {v.origin}</p>}
              </button>
            );
          })}
        </div>
      )}
      <Dialog open={!!open} onOpenChange={(o) => !o && setOpen(null)}>
        <DialogContent className="max-w-4xl bg-nx-dark border-white/10 p-0 overflow-hidden" data-testid="tv-vod-dialog">
          {open && (<>
            <div className="aspect-video bg-black"><VodPlayer v={open} /></div>
            <div className="p-5">
              <DialogTitle className="text-white font-serif text-xl">{open.title}</DialogTitle>
              <DialogDescription className="text-slate-400 mt-1">{open.description}{open.origin ? ` · Fuente original: ${open.origin}` : ""}</DialogDescription>
            </div>
          </>)}
        </DialogContent>
      </Dialog>
    </section>
  );
}
