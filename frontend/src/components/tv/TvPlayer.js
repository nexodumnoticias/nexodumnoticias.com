import React, { useEffect, useRef, useState } from "react";
import Hls from "hls.js";
import OffAirSlate from "@/components/tv/OffAirSlate";
import { mediaSrc, youtubeSrc } from "@/lib/tv";

function currentSource(d) {
  if (!d) return null;
  if (d.state === "live" || d.state === "breaking") return d.signal;
  if (d.state === "recorded") return d.video;
  return null;
}

function HlsVideo({ url, onFail }) {
  const ref = useRef(null);
  useEffect(() => {
    const v = ref.current;
    if (!v) return undefined;
    if (v.canPlayType("application/vnd.apple.mpegurl")) { v.src = url; return undefined; }
    if (!Hls.isSupported()) { onFail(); return undefined; }
    const hls = new Hls();
    hls.loadSource(url);
    hls.attachMedia(v);
    hls.on(Hls.Events.ERROR, (_, e) => { if (e.fatal) onFail(); });
    return () => hls.destroy();
  }, [url, onFail]);
  return <video ref={ref} className="w-full h-full bg-black" autoPlay muted playsInline controls data-testid="tv-player-hls" />;
}

function FileVideo({ url, startAt, onFail }) {
  const ref = useRef(null);
  const onMeta = () => { const v = ref.current; if (v && startAt > 0 && startAt < v.duration) v.currentTime = startAt; };
  return (
    <video ref={ref} src={mediaSrc(url)} className="w-full h-full bg-black" autoPlay muted playsInline controls
      onLoadedMetadata={onMeta} onError={onFail} data-testid="tv-player-file" />
  );
}

export default function TvPlayer({ data }) {
  const [failed, setFailed] = useState(false);
  const src = currentSource(data);
  const key = data ? `${data.state}|${src?.id || src?.url || ""}|${data.slot?.starts_at || ""}|${data.state === "recorded" ? data.ends_at : ""}` : "none";
  useEffect(() => { setFailed(false); }, [key]);

  const startAt = data ? data.offset_sec + (Date.now() - data.fetchedAt) / 1000 : 0;
  const onFail = () => setFailed(true);
  let body = null;
  if (!data || !src || failed) {
    body = <OffAirSlate next={data?.next} skew={data?.skew} reason={failed ? "La señal no está disponible en este momento." : ""} />;
  } else if (src.source_type === "hls") {
    body = <HlsVideo key={key} url={src.url} onFail={onFail} />;
  } else if (src.source_type === "file") {
    body = <FileVideo key={key} url={src.url} startAt={startAt} onFail={onFail} />;
  } else {
    const yt = youtubeSrc(src.url, data.state === "recorded" ? startAt : 0);
    body = yt ? (
      <iframe key={key} src={yt} title={src.title || "NEXODUM TV"} className="w-full h-full" data-testid="tv-player-youtube"
        allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
    ) : <OffAirSlate next={data.next} skew={data.skew} reason="La señal no está disponible en este momento." />;
  }
  return <div className="relative aspect-video bg-black overflow-hidden" data-testid="tv-player">{body}</div>;
}
