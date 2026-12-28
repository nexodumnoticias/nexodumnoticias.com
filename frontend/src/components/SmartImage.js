import React, { useState } from "react";
import { LogoMark } from "@/components/Logo";
import { imgSrc, imgSrcSet } from "@/lib/img";

// Imagen optimizada con carga diferida y placa institucional si el archivo no existe
export default function SmartImage({ src, alt = "", w = 960, sizes = "100vw", eager = false, className = "", testid, onUnavailable }) {
  const [state, setState] = useState(0);
  if (!src || state === 2) {
    return (
      <div className={`${className} bg-nx-dark flex items-center justify-center`} data-testid={testid ? `${testid}-fallback` : "img-fallback"}
        role="img" aria-label={alt || "NEXODUM"}
        style={{ backgroundImage: "radial-gradient(circle at 75% 25%, rgba(0,85,255,.35), transparent 50%), radial-gradient(circle at 20% 80%, rgba(255,107,53,.3), transparent 45%)" }}>
        <LogoMark size={44} className="opacity-80" />
      </div>
    );
  }
  const direct = state === 1;
  const url = direct ? src : imgSrc(src, w);
  const srcSet = direct ? undefined : imgSrcSet(src);
  const handleError = () => {
    // Una foto local puede tener una sola URL. Repetirla no dispara otro error.
    if (!direct && (url !== src || srcSet)) setState(1);
    else if (onUnavailable) onUnavailable();
    else setState(2);
  };
  return (
    <img src={url} srcSet={srcSet} sizes={sizes} alt={alt}
      loading={eager ? "eager" : "lazy"} decoding="async" fetchPriority={eager ? "high" : undefined}
      onError={handleError} className={className} data-testid={testid} />
  );
}
