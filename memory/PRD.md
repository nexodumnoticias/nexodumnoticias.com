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
