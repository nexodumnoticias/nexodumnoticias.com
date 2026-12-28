import React, { useState } from "react";
import SmartImage from "@/components/SmartImage";
import { youtubeThumb } from "@/lib/tv";

// Usar solo medios del mismo contenido. No descargar el video para armar una tarjeta.
function imageSources(item) {
  if (!item) return [];
  const gallery = Array.isArray(item.gallery) ? item.gallery : [];
  const firstPhoto = gallery.map((photo) => typeof photo === "string" ? photo : photo?.url)
    .find((url) => typeof url === "string" && url.trim());
  const video = item.source_type === "youtube" ? item.url : item.video;
  const sources = [
    item.image, item.thumbnail, item.video_file?.thumbnail,
    typeof video === "string" && youtubeThumb(video),
    item.youtube?.status === "published" && typeof item.youtube.url === "string" && youtubeThumb(item.youtube.url),
    firstPhoto,
  ].filter((url) => typeof url === "string" && url.trim());
  return [...new Set(sources.map((url) => url.trim()))];
}

function Photo({ sources, frame, children, original, ...props }) {
  const [index, setIndex] = useState(0);
  const src = sources[index];
  if (!src) return null;
  return (
    <div className={frame}>
      <SmartImage {...props} key={src} src={src} alt={src === original.image ? original.image_alt : ""}
        onUnavailable={() => setIndex(index + 1)} />
      {children}
    </div>
  );
}

export default function HomeMedia({ item, ...props }) {
  const sources = imageSources(item);
  // También reinicia los intentos al cambiar el programa de TV o la foto de una nota.
  return sources.length ? <Photo key={JSON.stringify(sources)} sources={sources} original={item} {...props} /> : null;
}
