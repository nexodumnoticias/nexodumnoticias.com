import React from "react";

const STEPS = [
  ["Respaldo web (activo hoy, sin costo)", "Grilla y continuidad calculadas por el reloj del servidor: todos los espectadores ven lo mismo en el mismo segundo. Es una programación sincronizada en cada navegador, no una señal continua. Sigue funcionando como respaldo automático si el servidor de emisión se detiene."],
  ["Servidor de emisión 24/7 (preparado, falta contratar)", "Un VPS con el motor NEXODUM TV (carpeta /playout: FFmpeg + MediaMTX en Docker) lee esta grilla, emite los videos propios y la placa institucional a YouTube Live por RTMPS las 24 h, aunque la computadora de la redacción esté apagada. Reconexión automática, salto al siguiente video ante fallas, caché local y modo autónomo si el panel no responde."],
  ["Directos desde OBS", "OBS transmite al servidor (rtmp://SERVIDOR:1935/live/studio con usuario y clave). Solo cuando el Administrador autoriza «OBS → Servidor 24/7» la señal sale al aire; al cortarse OBS vuelve sola la programación. Una única transmisión continua en YouTube."],
  ["Costos y requisitos", "720p30 a 3 Mbps ≈ 1 TB/mes de subida. Un VPS de 2 vCPU / 4 GB alcanza (ver informe de implementación con precios). YouTube Live: gratis, requiere canal verificado con transmisiones en vivo habilitadas."],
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
