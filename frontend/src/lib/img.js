import { API } from "@/lib/api";

const SIZES = [320, 480, 640, 960, 1280, 1600];

// Imágenes externas pasan por el optimizador del sitio (WebP redimensionado y en caché)
export function imgSrc(url, w = 960) {
  if (!url) return "";
  if (url.startsWith("/api/")) return `${API}${url.slice(4)}`;
  if (!/^https?:\/\//.test(url) || url.startsWith(API)) return url;
  return `${API}/img?u=${encodeURIComponent(url)}&w=${w}`;
}

export function imgSrcSet(url, max = 1600) {
  if (!url || !/^https?:\/\//.test(url) || url.startsWith(API)) return undefined;
  return SIZES.filter((s) => s <= max).map((s) => `${imgSrc(url, s)} ${s}w`).join(", ");
}
