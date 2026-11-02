import { useEffect, useRef, useState, useCallback } from "react";
import api, { API } from "@/lib/api";
import { toYoutubeEmbed } from "@/lib/media";

export const TZ = "America/Argentina/Buenos_Aires";
export const WEEKDAYS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"];
export const GENRES = {
  noticiero: "Noticiero", entrevista: "Entrevista", informe: "Informe especial", documental: "Documental",
  cultural: "Cultural", local: "Zárate · Lima · Campana", argentina: "Actualidad argentina",
  internacional: "Internacional", especial: "Cobertura especial",
};
export const TV_STATUS = {
  draft: { label: "Borrador", cls: "bg-orange-100 text-orange-700" },
  pending: { label: "Pendiente de aprobación", cls: "bg-violet-100 text-violet-700" },
  approved: { label: "Aprobado", cls: "bg-green-100 text-green-700" },
  rejected: { label: "Rechazado", cls: "bg-red-100 text-red-700" },
};

export const mediaSrc = (url) => (url && url.startsWith("/api/") ? `${API}${url.slice(4)}` : url);

export function youtubeSrc(url, start = 0) {
  const e = toYoutubeEmbed(url);
  if (!e) return "";
  const sep = e.includes("?") ? "&" : "?";
  const origin = encodeURIComponent(window.location.origin);
  return `${e}${sep}autoplay=1&mute=1&playsinline=1&rel=0&enablejsapi=1&origin=${origin}${start > 0 ? `&start=${Math.floor(start)}` : ""}`;
}

export function youtubeThumb(url) {
  const e = toYoutubeEmbed(url);
  const m = e && e.match(/embed\/([\w-]{11})/);
  return m ? `https://i.ytimg.com/vi/${m[1]}/hqdefault.jpg` : "";
}

export const fmtTime = (iso) =>
  new Date(iso).toLocaleTimeString("es-AR", { timeZone: TZ, hour: "2-digit", minute: "2-digit", hour12: false });
export const fmtDay = (iso) =>
  new Date(iso).toLocaleDateString("es-AR", { timeZone: TZ, weekday: "long", day: "numeric", month: "long" });
export const fmtDuration = (s) => {
  if (!s) return "—";
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
  return h ? `${h} h ${String(m).padStart(2, "0")} min` : `${m}:${String(sec).padStart(2, "0")}`;
};

// Estado del canal sincronizado con el reloj del servidor
export function useTvNow(pollMs = 30000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const timer = useRef(null);

  const load = useCallback(async () => {
    try {
      const t0 = Date.now();
      const { data: d } = await api.get("/tv/now");
      const skew = new Date(d.server_now).getTime() - (t0 + Date.now()) / 2;
      setData({ ...d, skew, fetchedAt: Date.now() });
      setError(false);
      clearTimeout(timer.current);
      if (d.ends_at) {
        const ms = new Date(d.ends_at).getTime() - (Date.now() + skew) + 1500;
        if (ms > 0 && ms < pollMs) timer.current = setTimeout(load, ms);
      }
    } catch (e) { setError(true); }
  }, [pollMs]);

  useEffect(() => {
    load();
    const id = setInterval(load, pollMs);
    return () => { clearInterval(id); clearTimeout(timer.current); };
  }, [load, pollMs]);

  return { data, error, reload: load };
}

export function useCountdown(targetIso, skew = 0) {
  const [left, setLeft] = useState(0);
  useEffect(() => {
    if (!targetIso) return undefined;
    const tick = () => setLeft(Math.max(0, Math.floor((new Date(targetIso).getTime() - (Date.now() + skew)) / 1000)));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [targetIso, skew]);
  const d = Math.floor(left / 86400), h = Math.floor((left % 86400) / 3600), m = Math.floor((left % 3600) / 60), s = left % 60;
  const pad = (n) => String(n).padStart(2, "0");
  return { left, text: d > 0 ? `${d}d ${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(h)}:${pad(m)}:${pad(s)}` };
}
