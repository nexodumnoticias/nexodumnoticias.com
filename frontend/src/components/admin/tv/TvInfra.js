import React from "react";

const STEPS = [
  ["Qué funciona hoy (sin costo)", "Grilla y continuidad calculadas por el reloj del servidor: todos los espectadores ven el mismo contenido en el mismo segundo. Las transmisiones en directo se hacen desde OBS hacia YouTube Live y se muestran embebidas en /en-vivo. Esto es una programación sincronizada, no una señal continua: cada navegador reproduce el video en la posición correspondiente."],
  ["Señal continua real 24/7 (opción gratuita)", "Un equipo propio encendido permanentemente (PC o mini-PC en la redacción) con OBS o FFmpeg emitiendo la playlist a YouTube Live las 24 h. Requiere conexión estable (≥ 6 Mbps de subida para 1080p) y un corte de energía/conexión interrumpe la señal."],
  ["Señal continua profesional (requiere aprobación de gasto)", "Servidor en la nube (VPS) con software de playout (p. ej. ffplayout u OBS headless) que emite 24/7 a YouTube Live y/o genera HLS propio; opcionalmente un CDN de video (Cloudflare Stream, Mux, AWS IVS) para no depender de YouTube. Costos estimados variables según audiencia; no se contrató nada."],
  ["Preparado para crecer", "Campo HLS ya disponible para conectar un CDN propio, subtítulos .vtt por video, idiomas de emisión, fuente original de retransmisiones y registro de auditoría. La API pública (/api/tv/now, /api/tv/schedule, /api/tv/videos) servirá para apps móviles y TV conectada."],
];

export default function TvInfra() {
  return (
    <div className="max-w-3xl space-y-4" data-testid="tv-infra">
      {STEPS.map(([t, d], i) => (
        <div key={t} className="bg-white border rounded-lg p-5 flex gap-4">
          <span className="font-serif font-black text-3xl text-nx-orange leading-none">{i + 1}</span>
          <div><p className="font-bold text-nx-dark">{t}</p><p className="text-sm text-gray-600 mt-1 leading-relaxed">{d}</p></div>
        </div>
      ))}
    </div>
  );
}
