import React, { useEffect, useRef, useState } from "react";
import { Volume2, Square } from "lucide-react";
import { useLanguage, T } from "@/context/LanguageContext";

export default function ArticleAudio({ article }) {
  const { language, status, translate } = useLanguage();
  const [playing, setPlaying] = useState(false);
  const [original, setOriginal] = useState(false);
  const generation = useRef(0);
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  useEffect(() => {
    setPlaying(false);
    setOriginal(false);
    return () => {
      generation.current++;
      if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
    };
  }, [article?.slug, language]);
  if (!supported || !article) return null;
  const toggle = async () => {
    if (playing) { generation.current++; window.speechSynthesis.cancel(); setPlaying(false); return; }
    const run = ++generation.current;
    setPlaying(true);
    setOriginal(false);
    let parts = [article.title, article.subtitle, ...(article.content || [])
      .filter((b) => !["image", "video", "demo"].includes(b.type))
      .map((b) => b.text)].filter((x) => typeof x === "string" && x.trim());
    let speechLang = "es-AR";
    if (language === "en" && status === "ready") {
      const translated = await Promise.all(parts.map(translate));
      if (generation.current !== run) return;
      if (translated.every((s, i) => s !== parts[i] || parts[i].length < 5)) {
        parts = translated; speechLang = "en-US";
      } else setOriginal(true);
    } else if (language === "en") setOriginal(true);
    if (generation.current !== run) return;
    window.speechSynthesis.cancel();
    const speakNext = (i) => {
      if (generation.current !== run) return;
      if (i === parts.length) { setPlaying(false); return; }
      const u = new SpeechSynthesisUtterance(parts[i]);
      u.lang = speechLang; u.rate = 0.95;
      u.onend = () => speakNext(i + 1);
      u.onerror = () => { if (generation.current === run) setPlaying(false); };
      window.speechSynthesis.speak(u);
    };
    speakNext(0);
  };
  return <div className="mt-4 flex flex-wrap items-center gap-3">
    <button type="button" data-testid="article-listen" className="nx-listen-article" onClick={toggle} aria-pressed={playing}>
      {playing ? <Square size={16} /> : <Volume2 size={18} />} <T>{playing ? "Detener audio" : "Escuchar noticia"}</T>
    </button>
    {original && playing && <span className="text-xs text-gray-500"><T>Lectura del original en español</T></span>}
  </div>;
}
