# NEXODUM — PRD

## Problem statement
Portal web periodístico profesional e independiente "NEXODUM" (lema: "Historias que nos conectan"). Estética de medio internacional moderno. Colores: azul oscuro/negro, blanco, naranja, azul eléctrico, acentos violeta. Cobertura: actualidad, culturas, historias, sociedad, mundo, especiales, multimedia, opinión. Debe parecer un medio periodístico, no una ONG/iglesia/organismo. Incluye CMS admin privado con JWT y arquitectura de roles.

## Architecture
- **Backend**: FastAPI + MongoDB (motor). JWT auth (bcrypt), roles con permisos (ROLE_PERMISSIONS). Seed idempotente de admin + ~64 artículos demo (seed_data.py). Endpoints: /api/home, /api/articles, /api/articles/{slug}, /api/auth/*, /api/admin/* (protegidos), /api/contact, /api/authors.
- **Frontend**: React + React Router + Tailwind + shadcn/ui + sonner. Logo en SVG/CSS (marca N degradado + globo). SEO por página (useSeo: title/meta/OG/JSON-LD NewsArticle). robots.txt + sitemap.xml en /public.
- **Auth**: JWT Bearer en localStorage (nx_token) + header Authorization. Cookie httpOnly también seteada. ProtectedRoute para /admin.

## Roles (arquitectura preparada)
- admin: acceso total (8 permisos)
- editor: create, edit, review, publish, unpublish
- journalist: create, edit (publicación sujeta a aprobación)
- contributor: create (solo borradores)

## User personas
- Lector: consume noticias por sección y notas individuales.
- Redacción (admin/editor/periodista/colaborador): gestiona contenidos vía CMS.

## Implemented — Iteración 2 (2026-06)
- **Carga de imágenes** (Emergent Object Storage): subida desde la compu para imagen principal, bloques de imagen en el cuerpo, y galería; con texto alternativo, epígrafe y crédito/fuente. Servidas públicas en /api/media/{path}. Componente ImageUploader (Subir/URL).
- **Flujo editorial**: estados draft → in_review → approved → published, más rejected y archived. Transiciones submit/approve/reject/return(con observaciones)/archive/publish/unpublish, con permisos por rol. Dashboard con filtros por estado y acciones contextuales; registra autor, editor responsable, creación, última edición y publicación.
- **Gestión de redacción**: ABM de usuarios desde /admin/usuarios (solo manage_users) con roles admin/editor/journalist/contributor; guardas (no auto-eliminación, al menos un admin). Referencia visual de roles/permisos.
- **Videos de YouTube**: cualquier URL (watch, youtu.be, shorts, live) se convierte en embed responsive (toYoutubeEmbed): video principal, bloques de video en el cuerpo y Multimedia. Solo reproducción embebida.
- Testing: backend 33/33; flujos de admin (dashboard, usuarios, editor) y YouTube verificados.

## Roles y permisos (actualizado)
- admin: create, edit, review, approve, publish, unpublish, delete, archive, submit, upload, manage_users, manage_sections
- editor: create, edit, review, approve, publish, unpublish, archive, submit, upload
- journalist: create, edit, submit, upload
- contributor: create, submit

## Implemented (2026-06)
- Home portada periodística: hero + destacadas + bloques por categoría + Voces y Comunidades + NEXODUM Investiga + NEXODUM Multimedia + Opinión.
- Rutas de sección funcionando: /actualidad /culturas /historias /sociedad /mundo /especiales (inmersiva) /multimedia (tabs) /opinion (diferenciada + disclaimer) /quienes-somos /contacto /buscar.
- Template completo de nota: categoría, título, bajada, autor, fecha/hora, tiempo lectura, imagen+epígrafe, cuerpo (párrafos/subtítulos/citas), imagen secundaria, fuentes, etiquetas, compartir, ¿Encontraste un error?, Derecho a respuesta, relacionadas, últimas.
- Header sticky (logo, menú, buscador, redes, menú móvil, EN VIVO), Footer completo.
- CMS admin: login, dashboard con stats + tabla (publicar/despublicar/editar/eliminar), editor de artículos con bloques, mensajes de contacto.
- Formulario de contacto guardado en DB, visible en admin.
- SEO básico + contenido claramente marcado DEMO.
- Testing: backend 22/22; flujos públicos y admin verificados.

## Credentials
admin@nexodum.com / Nexodum2026! (ver /app/memory/test_credentials.md)

## Backlog / próximos
- P1: Integrar videos reales de YouTube en Multimedia (campo video ya soportado).
- P1: Gestión de usuarios/roles en el admin (crear editores/periodistas/colaboradores).
- P2: Subida de imágenes con object storage (hoy se cargan por URL).
- P2: Envío por email de contactos y correcciones (Resend/SendGrid).
- P2: Flujo de aprobación editorial (cola de revisión para periodistas/colaboradores).

## NEXODUM TV — Iteración TV (2026-11) — SOLO PREVIEW, no publicado
- Backend `/app/backend/tv.py` (router factory): programas, videos (YouTube con verificación oEmbed / MP4-WEBM subida por partes a Object Storage, streaming con Range), grilla semanal (hora AR) + fecha única, continuidad 24/7 sincronizada por reloj del servidor, señal en vivo (YouTube Live/HLS), Último momento, config técnica (clave de emisión enmascarada), auditoría, aprobaciones.
- Prioridad: breaking > live > grilla aprobada > continuidad > FUERA DEL AIRE.
- Roles nuevos: producer; perms tv_admin/tv_manage/tv_prepare/tv_view. No-admin → cambios quedan "pending".
- Público `/en-vivo`; CMS `/redaccion-nexodum/tv`. Header "EN VIVO · NEXODUM TV" enlaza a /en-vivo.
- Fix "Video unavailable": el ID aqz-KE-bpKQ es válido e insertable (oEmbed 200); el error venía del bloqueo anti-bot de YouTube al navegador de capturas (IP de datacenter). Se agregó referrerPolicy + origin + enablejsapi, detección de errores con IFrame API → placa FUERA DEL AIRE y aviso en el panel; video DEMO propio MP4 (señal de prueba 2 min) en continuidad #0, verificado sincronizado entre 2 espectadores (<0,3 s).
- Testing: iteration_7 (backend 63/63, frontend OK).
## Backlog TV
- P1: Señal continua real 24/7 (playout OBS/FFmpeg → YouTube Live) — requiere infraestructura; no contratado.
- P2: Saltar automáticamente al siguiente video de continuidad si uno falla; subtítulos .vtt en reproductor; limpieza de subidas abandonadas.
- P2: Perfiles de autor, newsletter.

## Iteración 24/7 + Seguridad (2026-11) — SOLO PREVIEW
- `/app/playout/`: motor de emisión independiente (engine.py + MediaMTX, Docker Compose, install.sh, README, tests/local_e2e.sh). Alimentador ffmpeg → bus UDP → señal de programa (MediaMTX) → enlace RTMPS a YouTube. Prioridad: directo autorizado (OBS → servidor) > grilla > continuidad (solo archivos propios) > placa. Reconexión, salto de videos fallidos, caché, modo autónomo.
- Backend: /api/tv/playout/plan|heartbeat (X-Playout-Token, hash sha256), /api/admin/tv/playout/token|status; ajustes youtube_channel_id + playout_enabled; /tv/now en "modo canal" (embed live_stream?channel=) con respaldo automático si el latido tiene >60 s; breaking_active.
- Frontend: pestaña "Emisión 24/7"; fuente "OBS → Servidor 24/7" en directo/último momento/grilla; ID canal + switch en Configuración.
- Seguridad: anti-CSRF (cookie SameSite=Strict, acciones solo con Bearer), CORS sin credenciales con "*", permiso read_contacts (admin/editor), artículos acotados al autor para roles sin review, bloqueo de login (8 email+IP / 20 email en 15 min), regex escapado, heartbeat validado.
- Informe: /app/memory/NEXODUM_TV_24-7_INFORME.md. Tests: iteration_8 (68/68 backend, frontend OK).
- Pendiente: contratar VPS (≈ €5–6/mes) con aprobación, prueba real 48–72 h, subida >300 MB, alertas de caída.
- 2026-11: Kit de emisión para computadora propia: POST /api/admin/tv/playout/kit (zip con .env + token nuevo), botón en Emisión 24/7. desktop/: COMPROBAR-COMPATIBILIDAD (solo lectura, informe txt), INICIAR (pide solo la clave de YouTube; no cambia políticas/contraseñas), DETENER, LEEME con migración. Engine 1.0.1: User-Agent (Cloudflare 403), token anulado (401) ⇒ detiene la emisión (evita doble señal al migrar). Verificado: kit vía URL pública, emisión con Preview caído (45 s), revocación detiene ffmpeg. Pendiente: prueba real con YouTube en la PC del trabajo.

- 2026-11-06: YouTube — Publicación automática (Preview). backend/youtube.py (OAuth 2.0 web flow, refresh token cifrado con Fernet YOUTUBE_TOKEN_KEY en backend/.env; YOUTUBE_CLIENT_ID/SECRET PENDIENTES), cola yt_jobs (lease, reintentos 1/5/15/60/180 min, máx 5, cuota -> 6 h, subida reanudable 8 MB, verificación uploadStatus), dedupe article:path:test|pub, Shorts (vertical <=180 s), metadatos con autor periodista + enlace nexodumnoticias.com/{cat}/{slug}, tv_videos pendiente. Artículos: video_file/video_rights/video_rights_holder/video_credit (clean_video_file con dueño). Panel /redaccion-nexodum/youtube (solo admin). Auto-publicación bloqueada hasta conexión + prueba privada verificada (test_ok, se resetea al desconectar/cambiar canal). Tests: tests/test_youtube.py, tests/yt_mock_pipeline.py (Google simulado). iteration_9 OK. Facebook/Instagram = RSS/Metricool sin cambios.

- 2026-11-06: YouTube conectado en Preview (canal NEXODUM @nexodumnoticias UC6CLD1hqyK4ENaRydicqeaw), prueba privada verificada (EbKtYB-Qnww), auto_publish ON en Preview, default unlisted. Despliegue a nexodumnoticias.com solicitado por el usuario con el secreto OAuth original. PENDIENTE: rotación del secreto (usuario la difirió; NO borrar el secreto viejo en Google hasta cargar el nuevo vía tarjeta segura y republicar). En producción (DB separada) falta: Conectar YouTube + prueba privada antes de activar auto-publicación. Recomendado: publicar app OAuth (evita vencimiento 7 días).

- 2026-11-06: youtube.py: auto-publish can be enabled without test_ok if channel connected; while test_ok false, first real job uploads PRIVATE (first_validation) and on verify sets test_ok; then default privacy. Manual publish no longer requires test_ok. tests/test_youtube.py now skips when real channel connected (it uploaded real private video GbzAdJPhgzU by accident; user must delete in Studio). Redeploy to production requested.

- 2026-12-03 Renovación portada (PREVIEW, no desplegado): backup mongodump /app/backups/preview-20261117-1615; site_extras.py (img proxy /api/img con caché WebP y SSRF-safe redirects, /api/sitemap.xml, /api/news-sitemap.xml, publicidad /api/ads + admin CRUD + AdSense settings, /api/advertise); sección argentina; Home rediseñada (components/home/*), Header nuevo, AdSlot, SmartImage, /anuncia, /redaccion-nexodum/publicidad; robots.txt/sitemap.xml absolutos; listas sin content (velocidad). Auditoría prod: /app/memory/audit/prod_media.json (285 notas, ~57 imágenes Wikimedia 429 por hotlink -> resuelto con proxy; ~14 404/otros pendientes). Fixes seguridad: ownership edit/submit, cuentas inactivas bloqueadas. Pendiente: OG server-side, logout revoca JWT, último admin, video_rights obligatorio, adjunto contacto, URLs Instagram/Facebook vacías.

- 2026-12-03 (2): reader.py: /api/share/{cat}/{slug} (OG para bots, redirect humanos; og:image via /api/img f=jpg), /api/articles/{slug}/view + /api/most-read (7 días), /api/site-settings + PUT /api/admin/site-settings/socials (manage_sections), /api/admin/media-review(/run) (perm review, SSRF-safe). Frontend: share WhatsApp/FB/X/LinkedIn usan share URL, MostRead en home, lib/site.js useSocials en Header/Footer, admin /redaccion-nexodum/redes y /revision-multimedia. Informe prod: /app/memory/audit/INFORME_IMAGENES.md (11 rotas + 8 sin foto). Fixes: author_id preservado para no-review, periodista no despublica vía PUT, ventana 7 días, media review sin SSRF. Pendiente: OG en URL normal (requiere servidor), revocar JWT en logout, ocultar YouTube si se vacía, contributor/producer no pueden editar borradores propios.

- 2026-12-09: Colaborador/productor pueden editar sus propios borradores (draft/rejected) vía PUT /admin/articles/{id} (sin perm edit); verificado con curl (200 propio draft, 403 in_review/ajeno). MostRead con miniatura, número y lecturas; se muestra con >=1 nota. Usuario inició un despliegue a producción (notificación). Redes oficiales: pendiente que el usuario pase URLs.

- 2026-12-09 (2): Menú móvil con bloque "Redes sociales" arriba (Instagram, Facebook, YouTube); DEFAULT_SOCIALS incluye IG/FB oficiales (TikTok/X vacíos); useSocials ya no cae al default de constants. Despliegue a producción aprobado por Fernando Parente y despachado.
