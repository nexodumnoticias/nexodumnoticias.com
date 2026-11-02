# Informe de implementación — NEXODUM TV 24/7
Fecha: noviembre 2026 · Entorno: **solo Preview (nada publicado en producción)**

## 1. Qué se construyó
| Pieza | Estado |
|---|---|
| Motor de emisión independiente (`/playout/engine.py`, FFmpeg + MediaMTX, Docker) | Listo y probado localmente |
| API del servidor de emisión en el panel (`/api/tv/playout/plan`, `/heartbeat`, token) | Listo y probado |
| Pestaña **Emisión 24/7** (estado en vivo del servidor, token, registro) | Lista y probada |
| Fuente «OBS → Servidor 24/7» en directo, Último momento y grilla | Lista y probada |
| /en-vivo con la señal continua del canal de YouTube + respaldo web automático | Listo y probado (con canal de prueba) |
| Reproductor web actual (grilla + continuidad sincronizada) | Sin cambios, queda como respaldo |
| Correcciones de seguridad graves y medias | Aplicadas y probadas |

## 2. Cómo funciona la señal
- El servidor lee cada 15 s la grilla aprobada y emite **una sola transmisión continua** a YouTube Live (RTMPS, 720p30, H.264 3 Mbps CBR, keyframe 2 s, AAC 128 kbps).
- Prioridad: Último momento / directo autorizado → grilla → continuidad → placa institucional con el próximo programa.
- OBS envía al servidor; **solo sale al aire si el Administrador lo autoriza** en el panel. Si OBS se corta, vuelve sola la programación.
- Recuperación: la salida a YouTube se reconecta sola (espera 2 s → 60 s) sin cortar la señal de programa; un video que falla se salta y se excluye 10 min; los videos se guardan en caché local; si el panel no responde, sigue la continuidad en modo autónomo; Docker reinicia los servicios ante caídas o reinicio del VPS.
- La web: con la señal 24/7 activa, /en-vivo muestra el directo del canal. Si el servidor deja de reportar durante 60 s, la web vuelve sola al reproductor de respaldo.
- Los videos de YouTube de la videoteca no se reemiten en la señal 24/7 (términos de YouTube). La señal 24/7 usa solo **videos propios subidos al panel**.

## 3. Resultado de las pruebas (local, OBS y YouTube simulados)
| Prueba | Resultado |
|---|---|
| Emisión de programación grabada desde el panel | OK |
| Cambio de video / fin de ciclo sin cortar la salida | OK (0 reinicios de la señal de programa) |
| OBS transmitiendo sin autorización del admin | OK: no sale al aire |
| OBS con clave incorrecta | OK: rechazado |
| Directo autorizado | OK: pasa a EN DIRECTO en ≤ 15 s |
| Corte de OBS | OK: vuelve a la programación en ≤ 20 s |
| Caída del enlace a YouTube | OK: reconexión automática |
| Panel caído / token inválido | OK: sigue al aire en modo autónomo |
| Consumo de CPU (720p30 veryfast) | ≈ 0,2 núcleos en placa simple; estimado 0,6–1 núcleo con video real |
| Tests automáticos backend | 68/68 OK · frontend OK (iteration_8) |

**No probado todavía (requiere servidor contratado y canal real):** transmisión real a YouTube por RTMPS, estabilidad de varios días, conexión de OBS por Internet.

## 4. Requisitos para activar 24/7
1. **VPS** Linux (Ubuntu 22.04/24.04), 2 vCPU, 4 GB RAM, 40 GB+ de disco, ≥ 1 TB/mes de tráfico, IP pública.
2. **Canal de YouTube** con transmisiones en vivo habilitadas (verificación de teléfono; la primera habilitación puede demorar 24 h). En la transmisión: latencia normal y **finalización automática desactivada**.
3. Copiar URL RTMPS + clave de YouTube en el `.env` del servidor (recomendado: la clave queda solo en el servidor).
4. Generar el token en **Emisión 24/7** y cargarlo en el `.env`.
5. Subir videos propios (MP4 hasta 300 MB por archivo) y aprobarlos para continuidad.
6. Cargar el **ID del canal (UC…)** y activar **Señal 24/7** en Configuración técnica.
7. Publicar el sitio cuando lo autorices (hoy todo está en Preview).

## 5. Costos mensuales estimados (precios públicos octubre/noviembre 2026, sin IVA)
| Opción | Recursos | Costo/mes | Comentario |
|---|---|---|---|
| OVHcloud VPS-1 | 2 vCPU · 4 GB · tráfico ilimitado | ≈ €4,50 | El más barato; puerto 500 Mbps |
| Contabo Cloud VPS 10 | 3–4 vCPU · 8 GB · 32 TB | ≈ €5,50 | Más recursos; CPU compartida, rendimiento variable |
| Hetzner Cloud CX23 | 2 vCPU · 4 GB · 20 TB | ≈ €6 (con IPv4) | Muy estable; stock limitado en 2026 |
| Equipo propio en la redacción | PC/mini-PC + Internet ≥ 6 Mbps de subida | €0 + luz | Depende de la energía y la conexión local |
| YouTube Live | Ingesta y distribución | **€0** | Sin costo |

Tráfico estimado: 3,1 Mbps × 30 días ≈ **1 TB/mes de subida** (incluido en todas las opciones).
**Recomendación:** Hetzner CX23 u OVHcloud VPS-1 (≈ €5–6/mes). No se contrató nada.

## 6. Auditoría de seguridad
| Hallazgo | Gravedad | Estado |
|---|---|---|
| Falsificación de acciones desde otros sitios (CSRF) con la cookie de sesión | Alta | **Corregido**: cookie SameSite=Strict y las acciones exigen el token del encabezado |
| CORS reflejaba cualquier origen con credenciales | Alta | **Corregido**: sin credenciales cuando el origen es «*» |
| Cualquier rol leía mensajes de contacto y borradores ajenos | Media | **Corregido**: mensajes solo Admin/Editor; periodistas y colaboradores ven solo sus notas |
| Sin bloqueo por intentos de acceso fallidos | Baja | **Corregido**: 8 intentos por email+IP o 20 por email en 15 min → espera de 15 min |
| Búsqueda pública vulnerable a expresiones costosas (ReDoS) | Baja | **Corregido** |
| Datos del latido del servidor sin validar | Baja | **Corregido** |
| Contraseña de administrador por defecto escrita en el código (solo para el primer arranque) | Baja | Informado: quitarla al publicar (ya existe la cuenta) |
| Sin registro de auditoría de inicios de sesión y cambios de notas/usuarios | Baja | Informado (la TV sí tiene registro) |
| OBS por RTMP sin cifrar hacia el servidor | Baja | Informado: usar SRT con clave o VPN; la salida a YouTube va cifrada (RTMPS) |
No se modificaron noticias, usuarios, contraseñas ni la configuración del diario.

## 7. Qué falta
- Contratar el VPS (con tu aprobación) e instalar con `playout/install.sh` (≈ 30 min).
- Prueba real de 48–72 h con YouTube antes de anunciar el canal.
- Para programas de más de 300 MB: subida directa al servidor o mayor límite de carga (próxima iteración).
- Monitoreo externo opcional (alerta por email si el servidor deja de reportar).
