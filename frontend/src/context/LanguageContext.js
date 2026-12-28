import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

const EN = {
  "INICIO":"HOME","Inicio":"Home","ARGENTINA":"ARGENTINA","Argentina":"Argentina","ACTUALIDAD":"CURRENT AFFAIRS","Actualidad":"Current Affairs",
  "CULTURAS":"CULTURE","Culturas":"Culture","HISTORIAS":"STORIES","Historias":"Stories","SOCIEDAD":"SOCIETY","Sociedad":"Society","MUNDO":"WORLD","Mundo":"World",
  "ESPECIALES":"SPECIAL REPORTS","Especiales":"Special Reports","MULTIMEDIA":"MULTIMEDIA","Multimedia":"Multimedia","OPINIÓN":"OPINION","Opinión":"Opinion",
  "QUIÉNES SOMOS":"ABOUT US","Quiénes somos":"About us","CONTACTO":"CONTACT","Contacto":"Contact","ANUNCIÁ EN NEXODUM":"ADVERTISE WITH NEXODUM",
  "Anunciá en NEXODUM":"Advertise with NEXODUM","Historias que nos conectan":"Stories that connect us","Historias que nos conectan.":"Stories that connect us.",
  "NOTICIAS":"NEWS","Edición internacional":"International edition","MÁS":"MORE","Buscar":"Search","Buscar noticias, temas, autores…":"Search news, topics, authors…",
  "Menú":"Menu","Redes sociales":"Social media","Secciones":"Sections","Sección":"Section","Institucional":"About Nexodum","Legales":"Legal",
  "Política Editorial":"Editorial Policy","Política de Correcciones":"Corrections Policy","Derecho a Respuesta":"Right of Reply","Privacidad":"Privacy","Términos y Condiciones":"Terms and Conditions",
  "Último momento":"Breaking news","Última hora":"Breaking news","EN VIVO":"LIVE","Lo último":"Latest news","Lo más leído":"Most read","En portada":"Top stories","Ver todo":"View all","Ver todo →":"View all →","Leer más":"Read more","Más de":"More from",
  "Medio de comunicación independiente dedicado al periodismo, la información y la producción de contenidos sobre sociedad, culturas, comunidades y actualidad.":"An independent news outlet covering current affairs, society, culture and communities.",
  "Medio de comunicación independiente.":"Independent news media.","NEXODUM no representa a ninguna religión, iglesia, colectividad, partido político u organismo estatal.":"NEXODUM does not represent any religion, church, community, political party or government agency.",
  "El país, sus provincias y su gente.":"The country, its provinces and its people.","Política, economía, sociedad y vida de las provincias argentinas.":"Politics, economy, society and life across Argentina’s provinces.",
  "Lo que pasa, cuando y donde pasa.":"The news, as it happens.","Acontecimientos, instituciones, derechos y vida comunitaria.":"Events, institutions, rights and community life.",
  "Identidades, tradiciones y diversidad.":"Identities, traditions and diversity.","Colectividades, inmigración, gastronomía, lenguas y patrimonio.":"Communities, immigration, food, languages and heritage.",
  "Voces reales, historias que inspiran.":"Real voices, inspiring stories.","Historias de vida, familias, migrantes y testimonios.":"Life stories, families, migrants and personal accounts.",
  "Derechos, convivencia y desafíos comunes.":"Rights, coexistence and common challenges.","Derechos humanos, inclusión, convivencia y diálogo social.":"Human rights, inclusion, coexistence and social dialogue.",
  "Miradas globales, impactos locales.":"Global perspectives, local impact.","Conflictos, migraciones, diásporas y derechos humanos.":"Conflicts, migration, diasporas and human rights.",
  "Periodismo de profundidad.":"In-depth journalism.","Investigaciones, informes, documentales y coberturas especiales.":"Investigations, reports, documentaries and special coverage.",
  "Videos, podcasts y documentales.":"Videos, podcasts and documentaries.","Videos, entrevistas, podcast, documentales, galerías y transmisiones.":"Videos, interviews, podcasts, documentaries, galleries and broadcasts.",
  "Columnas de análisis y reflexión.":"Analysis and reflection.","Columnas de opinión de nuestros columnistas e invitados.":"Opinion columns by our contributors and guests.",
  "Noticias relacionadas":"Related stories","Últimas noticias":"Latest news","Nota no encontrada":"Article not found","Volver al inicio":"Back to home","Compartir":"Share","Fuentes":"Sources","Galería":"Gallery",
  "¿Encontraste un error?":"Found an error?","Reportar corrección →":"Request a correction →","Derecho a respuesta / réplica":"Right of reply","Ejercer derecho a réplica →":"Exercise your right of reply →",
  "En NEXODUM estamos comprometidos con la precisión. Podés comunicarte con nuestra redacción para solicitar una corrección.":"NEXODUM is committed to accuracy. Contact our newsroom to request a correction.",
  "Si sos aludido en esta nota, tenés derecho a solicitar una respuesta o réplica.":"If you are mentioned in this story, you may request a reply.",
  "No hay artículos disponibles.":"No articles available.","No encontramos resultados para tu búsqueda.":"No results found.","Resultados para":"Results for",
  "Todos":"All","Videos":"Videos","Entrevistas":"Interviews","Podcast":"Podcast","Documentales":"Documentaries","Galerías":"Galleries","Transmisiones":"Broadcasts","No hay contenidos en esta categoría todavía.":"No content in this category yet.",
  "Especiales · NEXODUM Investiga":"Special Reports · NEXODUM Investigates","Informes, investigaciones, derechos humanos y trabajos periodísticos especiales.":"Reports, investigations, human rights and special journalism.",
  "Investigación":"Investigation","Especial":"Special report","Noticia":"News","Reportaje":"Feature","Entrevista":"Interview","Video":"Video","NEXODUM Multimedia":"NEXODUM Multimedia",
  "Videos, entrevistas, podcasts, documentales y transmisiones.":"Videos, interviews, podcasts, documentaries and broadcasts.",
  "Videos, entrevistas, podcasts, documentales, galerías y transmisiones. Espacio preparado para integrar videos de YouTube.":"Videos, interviews, podcasts, documentaries, galleries and broadcasts.",
  "Análisis y reflexión":"Analysis and reflection","Las opiniones expresadas por columnistas e invitados son responsabilidad de sus autores y no necesariamente representan la posición editorial de NEXODUM.":"Opinions expressed by contributors and guests are their own and do not necessarily reflect NEXODUM’s editorial position.",
  "Análisis, entrevistas y coberturas especiales en vivo.":"Live analysis, interviews and special coverage.","FUERA DEL AIRE":"OFF AIR","PROGRAMACIÓN GRABADA":"RECORDED PROGRAMMING","Señal NEXODUM TV":"NEXODUM TV channel",
  "Continuidad NEXODUM TV":"NEXODUM TV continuity","A continuación":"Up next","Comienza en":"Starts in","No hay programas próximos en grilla.":"No upcoming programs scheduled.","Producciones originales":"Original productions","Programas":"Programs",
  "Fuente original:":"Original source:","Retransmisión autorizada":"Authorized rebroadcast","Voces y comunidades":"Voices and communities","Testimonio":"Testimony",
  "Testimonios de comunidades, colectividades, especialistas y referentes culturales y sociales.":"Accounts from communities, cultural leaders and specialists.",
  "Todavía no hay lecturas registradas en los últimos 7 días.":"No views recorded in the last seven days.","lectura":"read","lecturas":"reads","Escuchar noticia":"Listen to story","Detener audio":"Stop audio","Lectura del original en español":"Listening to the Spanish original"
};
const has = (s) => Object.prototype.hasOwnProperty.call(EN, s);
const fallback = { language: "es", t: (s) => s, status: "idle", selectLanguage: () => {}, translate: async (s) => s };
const LanguageContext = createContext(fallback);
export const useLanguage = () => useContext(LanguageContext);

export function LanguageProvider({ children }) {
  const [language, setLanguage] = useState(() => {
    try { return localStorage.getItem("nx_language") === "en" ? "en" : "es"; } catch { return "es"; }
  });
  const [status, setStatus] = useState("idle");
  const translator = useRef(null), starting = useRef(null), cache = useRef(new Map());
  const ensureTranslator = useCallback(async () => {
    if (translator.current || starting.current) return starting.current;
    if (!("Translator" in window)) { setStatus("unsupported"); return; }
    setStatus("loading");
    const p = (async () => {
      try {
        const options = { sourceLanguage: "es", targetLanguage: "en" };
        if (await window.Translator.availability(options) === "unavailable") { setStatus("unsupported"); return; }
        translator.current = await window.Translator.create(options);
        setStatus("ready");
      } catch { setStatus("activation"); }
      finally { starting.current = null; }
    })();
    starting.current = p;
    return p;
  }, []);
  const selectLanguage = useCallback((next) => {
    if (!["es", "en"].includes(next)) return;
    setLanguage(next);
    try { localStorage.setItem("nx_language", next); } catch {}
    if (next === "en") ensureTranslator();
  }, [ensureTranslator]);
  useEffect(() => {
    document.documentElement.lang = language;
    if (language === "en" && status === "idle") ensureTranslator();
    return () => { document.documentElement.lang = "es"; };
  }, [language, status, ensureTranslator]);
  const translate = useCallback(async (s) => {
    if (typeof s !== "string" || !s.trim()) return s;
    if (has(s)) return EN[s];
    if (!translator.current) return s;
    const entries = cache.current;
    if (!entries.has(s)) {
      const p = Promise.resolve().then(() => translator.current.translate(s))
        .then((out) => typeof out === "string" && out.trim() ? out : s)
        .catch(() => { entries.delete(s); return s; });
      entries.set(s, p);
      if (entries.size > 700) entries.delete(entries.keys().next().value);
    }
    return entries.get(s);
  }, []);
  const value = useMemo(() => ({
    language, status, selectLanguage, translate, t: (s) => language === "en" && has(s) ? EN[s] : s
  }), [language, status, selectLanguage, translate]);
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function T({ children }) {
  const { language, status, t, translate } = useLanguage();
  const original = typeof children === "string" ? children : null;
  const fixed = original === null ? null : t(original);
  const [result, setResult] = useState(null);
  useEffect(() => {
    let current = true;
    if (language === "en" && original && fixed === original && !has(original) && status === "ready") {
      translate(original).then((value) => { if (current) setResult({ original, value }); });
    }
    return () => { current = false; };
  }, [language, status, original, fixed, translate]);
  if (original === null) return children ?? null;
  if (language === "es") return original;
  if (has(original)) return fixed;
  const value = result?.original === original ? result.value : original;
  return value === original ? <span lang="es">{original}</span> : value;
}

export function LanguageNotice() {
  const { language, status, selectLanguage } = useLanguage();
  if (language !== "en") return null;
  return <div className="nx-language-notice" lang="en" role="status">
    {status === "ready" ? "English edition · News translations are generated on your device. The Spanish version is the original."
      : status === "loading" ? "Preparing English news translations on your device…"
      : status === "unsupported" ? "English navigation is available. Automatic news translation is not supported by this browser; the original Spanish text is shown."
      : <>English navigation is available. <button type="button" onClick={() => selectLanguage("en")}>Enable English news translation</button> if your browser supports it.</>}
  </div>;
}
