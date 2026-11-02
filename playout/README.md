# NEXODUM TV — Servidor de emisión 24/7

Motor de emisión independiente del navegador. Lee la grilla y la continuidad aprobadas en el panel
(`/redaccion-nexodum/tv`) y emite una única señal continua a YouTube Live por RTMPS, aunque la
computadora de la redacción esté apagada.

```
                    ┌──────────── VPS (Docker) ─────────────────────────────┐
 OBS ──RTMP/SRT──►  │ MediaMTX  live/studio ─┐                              │
                    │                        ▼                              │
 Panel NEXODUM ◄──► │ engine.py ─► alimentador ffmpeg ─UDP─► programa ─► enlace ──RTMPS──► YouTube Live
 (grilla, token)    │   (video / directo / placa)            (MediaMTX)     │
                    └────────────────────────────────────────────────────────┘
```

## Prioridad de emisión
1. Último momento / directo **autorizado por el Administrador** con fuente «OBS → Servidor 24/7» (si OBS está enviando señal).
2. Bloque de grilla aprobado (video propio).
3. Continuidad automática (videos propios aprobados, orden del panel, sincronizada con la web).
4. Placa institucional «NEXODUM TV» con el próximo programa.

Si OBS se corta, vuelve sola la programación. Si un video falla, se salta al siguiente y se
excluye 10 minutos. Si la salida a YouTube se cae, se reconecta con espera progresiva (2 s → 60 s)
sin detener la señal de programa. Si el panel no responde, sigue con la continuidad guardada.
Los videos de YouTube de la videoteca **no** se reemiten (términos de YouTube): solo archivos propios.

## Instalación (Ubuntu 22.04/24.04, 2 vCPU / 4 GB)
1. Panel → NEXODUM TV → **Emisión 24/7** → *Generar token* (copiarlo).
2. YouTube Studio → Emitir → Transmisión: copiar URL RTMPS y clave. Desactivar «finalización automática».
3. En el servidor:
   ```bash
   git clone <repositorio> && cd <repositorio>/playout
   cp .env.example .env && nano .env      # NEXODUM_API, PLAYOUT_TOKEN, OUTPUT_URL, OBS_PASSWORD
   sudo bash install.sh
   docker compose logs -f engine
   ```
4. Panel → Configuración técnica: cargar **ID del canal (UC…)** y activar **Señal 24/7**.
   `/en-vivo` mostrará la transmisión continua del canal; si el servidor deja de reportar
   durante 60 s, vuelve automáticamente al reproductor web de respaldo.

## OBS
- Servidor: `rtmp://IP-DEL-SERVIDOR:1935/live` · Clave: `studio?user=obs&pass=OBS_PASSWORD`
- Recomendado en redes inestables (SRT): `srt://IP:8890?streamid=publish:live/studio:obs:OBS_PASSWORD`
- 1280×720, 30 fps, x264 CBR 3000 kbps, keyframe 2 s, AAC 128 kbps.
- Para salir al aire: Panel → Control de emisión → *OBS → Servidor 24/7* → **Autorizar salida al aire**.
  Sin autorización, la señal de OBS queda en espera (sirve para ensayos).

## Prueba local
`tests/local_e2e.sh` simula OBS y YouTube con MediaMTX local y verifica: programación grabada,
OBS sin autorización (no sale), clave OBS incorrecta (rechazada), directo autorizado, corte de OBS
(vuelve la programación), caída del enlace (reconexión) y fin del directo.
