import React, { useEffect, useState } from "react";
import { T } from "@/context/LanguageContext";
import { useParams, Link } from "react-router-dom";
import { Facebook, Twitter, Linkedin, Link2, AlertTriangle, MessageSquareReply, Tag, MessageCircle } from "lucide-react";
import api, { API } from "@/lib/api";
import useSeo from "@/hooks/useSeo";
import NewsCard from "@/components/NewsCard";
import { CATEGORY_META, TYPE_LABELS, formatDate, formatTime } from "@/lib/constants";
import { toYoutubeEmbed } from "@/lib/media";
import { toast } from "sonner";
import { mediaSrc } from "@/lib/tv";
import SmartImage from "@/components/SmartImage";
import BreakingBar from "@/components/home/BreakingBar";
import { LogoMark } from "@/components/Logo";
import AdSlot from "@/components/AdSlot";
import ArticleAudio from "@/components/ArticleAudio";

function Block({ block }) {
  if (block.type === "subtitle") return <h2><T>{block.text}</T></h2>;
  if (block.type === "quote")
    return <blockquote className="border-l-4 border-nx-orange pl-5 my-8 font-serif text-xl md:text-2xl italic text-nx-dark leading-snug"><T>{block.text}</T></blockquote>;
  if (block.type === "image" && block.url)
    return (
      <figure className="my-8">
        <SmartImage src={block.url} alt={block.alt || ""} w={960} sizes="(min-width: 768px) 768px, 100vw" className="w-full rounded-md" />
        {(block.caption || block.credit) && <figcaption className="mt-2 text-xs text-gray-500 italic"><T>{block.caption}</T>{block.credit ? ` · ${block.credit}` : ""}</figcaption>}
      </figure>
    );
  if (block.type === "video") {
    const embed = toYoutubeEmbed(block.url);
    if (!embed) return null;
    return <div className="my-8 aspect-video rounded-md overflow-hidden bg-black"><iframe className="w-full h-full" src={embed} title="video" loading="lazy" referrerPolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowFullScreen /></div>;
  }
  if (block.type === "demo")
    return <div className="my-8 bg-nx-soft border border-gray-200 rounded-md p-4 text-sm text-gray-500 flex gap-2"><Info /> <span><T>{block.text}</T></span></div>;
  return <p><T>{block.text}</T></p>;
}
function Info() { return <span className="text-[10px] font-bold uppercase tracking-widest bg-gray-200 text-gray-600 px-2 py-1 rounded self-start">Demo</span>; }

export default function ArticleDetail() {
  const { slug } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    setData(null); setError(false);
    api.get(`/articles/${slug}`).then((r) => setData(r.data)).catch(() => setError(true));
    const k = `nx-view-${slug}`;
    if (!sessionStorage.getItem(k)) { sessionStorage.setItem(k, "1"); api.post(`/articles/${slug}/view`).catch(() => {}); }
  }, [slug]);

  const article = data?.article;
  const meta = article && CATEGORY_META[article.category];

  useSeo(article ? {
    title: article.title, description: article.subtitle, image: article.image, type: "article",
    jsonLd: {
      "@context": "https://schema.org", "@type": "NewsArticle", headline: article.title,
      description: article.subtitle, image: [article.image], datePublished: article.date,
      dateModified: article.updated_at || article.date, mainEntityOfPage: `https://nexodumnoticias.com/${article.category}/${article.slug}`,
      articleSection: meta?.label, author: [{ "@type": "Person", name: article.author }],
      publisher: { "@type": "NewsMediaOrganization", name: "NEXODUM Noticias", url: "https://nexodumnoticias.com" },
    },
  } : {});

  if (error) return (
    <div className="max-w-container mx-auto px-4 py-32 text-center">
      <h1 className="font-serif text-3xl font-black text-nx-dark"><T>Nota no encontrada</T></h1>
      <Link to="/" className="mt-4 inline-block text-nx-orange font-bold"><T>Volver al inicio</T></Link>
    </div>
  );
  if (!data) return <div className="max-w-3xl mx-auto px-4 py-20 animate-pulse space-y-4"><div className="h-8 bg-gray-100 rounded w-1/3" /><div className="h-16 bg-gray-100 rounded" /><div className="h-96 bg-gray-100 rounded" /></div>;

  const share = (net) => {
    const url = `${API}/share/${article.category}/${article.slug}`;
    const maps = {
      whatsapp: `https://wa.me/?text=${encodeURIComponent(`${article.title} ${url}`)}`,
      facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`,
      x: `https://twitter.com/intent/tweet?url=${encodeURIComponent(url)}&text=${encodeURIComponent(article.title)}`,
      linkedin: `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`,
    };
    if (net === "copy") { navigator.clipboard.writeText(url); toast.success("Enlace copiado"); return; }
    window.open(maps[net], "_blank", "noopener");
  };

  return (
    <div data-testid="article-detail">
      <BreakingBar />
      <article className="max-w-4xl mx-auto px-4 sm:px-6 pt-6 md:pt-8 pb-6">
        <nav className="text-xs text-gray-500 mb-4 flex items-center gap-2" aria-label="breadcrumb">
          <Link to="/" className="hover:text-[#D7141A]"><T>Inicio</T></Link><span>/</span>
          <Link to={`/${article.category}`} className="hover:text-[#D7141A]"><T>{meta?.label}</T></Link>
        </nav>
        <div className="flex items-center gap-3 mb-3 border-b border-gray-200 pb-2">
          <Link to={`/${article.category}`} className="text-[12px] font-black uppercase tracking-[0.14em] text-[#D7141A]" data-testid="article-category"><T>{meta?.label}</T></Link>
          {article.type && article.type !== "noticia" && <span className="text-[11px] uppercase tracking-widest text-gray-500 font-semibold"><T>{TYPE_LABELS[article.type]}</T></span>}
          {article.breaking && <span className="text-[10px] font-bold tracking-widest uppercase bg-[#D7141A] text-white px-2 py-0.5"><T>Último momento</T></span>}
        </div>
        <h1 className="font-serif font-black text-[30px] leading-[1.1] md:text-5xl md:leading-[1.06] tracking-tight text-nx-dark" data-testid="article-title"><T>{article.title}</T></h1>
        {article.subtitle && <p className="mt-3 md:mt-4 text-base md:text-xl text-gray-700 leading-relaxed"><T>{article.subtitle}</T></p>}

        <ArticleAudio key={article.slug} article={article} />

        <div className="mt-5 flex items-center justify-between flex-wrap gap-3 py-3 border-y border-gray-200">
          <div className="flex items-center gap-3 text-sm">
            {article.author_avatar
              ? <SmartImage src={article.author_avatar} alt={article.author} w={320} sizes="36px" className="w-9 h-9 rounded-full object-cover" />
              : <span className="w-9 h-9 rounded-full bg-nx-dark flex items-center justify-center"><LogoMark size={22} /></span>}
            <span className="font-bold text-nx-dark" data-testid="article-author">{article.author || "Redacción NEXODUM"}</span>
            <span className="hidden sm:block w-px h-4 bg-gray-300" />
            <span className="text-xs text-gray-500 basis-full sm:basis-auto -mt-2 sm:mt-0 pl-12 sm:pl-0" data-testid="article-date">{formatDate(article.date)}, {formatTime(article.date)} · {article.reading_time} min</span>
          </div>
          <div className="flex items-center gap-1" data-testid="share-buttons">
            <span className="text-xs font-semibold text-gray-600 mr-1"><T>Compartir</T></span>
            <button onClick={() => share("whatsapp")} data-testid="share-whatsapp" aria-label="Compartir en WhatsApp" className="p-2 text-gray-700 hover:text-[#25D366] transition-colors"><MessageCircle size={17} /></button>
            <button onClick={() => share("facebook")} data-testid="share-facebook" aria-label="Compartir en Facebook" className="p-2 text-gray-700 hover:text-[#1877F2] transition-colors"><Facebook size={17} /></button>
            <button onClick={() => share("x")} data-testid="share-x" aria-label="Compartir en X" className="p-2 text-gray-700 hover:text-black transition-colors"><Twitter size={17} /></button>
            <button onClick={() => share("linkedin")} data-testid="share-linkedin" aria-label="Compartir en LinkedIn" className="p-2 text-gray-700 hover:text-[#0A66C2] transition-colors"><Linkedin size={17} /></button>
            <button onClick={() => share("copy")} data-testid="share-copy" aria-label="Copiar enlace" className="p-2 text-gray-700 hover:text-[#D7141A] transition-colors"><Link2 size={17} /></button>
          </div>
        </div>
      </article>

      <figure className="max-w-4xl mx-auto px-4 sm:px-6 mb-8">
        {toYoutubeEmbed(article.video) ? (
          <div className="aspect-video overflow-hidden bg-black">
            <iframe className="w-full h-full" src={toYoutubeEmbed(article.video)} title={article.title} referrerPolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowFullScreen data-testid="article-video" />
          </div>
        ) : article.video_file?.url ? (
          <video src={mediaSrc(article.video_file.url)} poster={article.image || undefined} controls playsInline preload="metadata"
            className={`bg-black ${article.video_file.height > article.video_file.width ? "max-h-[80vh] mx-auto" : "w-full"}`} data-testid="article-video-file" />
        ) : (
          <SmartImage src={article.image} alt={article.image_alt || article.title} eager w={1280} sizes="(min-width: 896px) 896px, 100vw" className="w-full aspect-[16/9] object-cover" testid="article-main-image" />
        )}
        {(article.image_caption || article.image_credit) && (
          <figcaption className="mt-2 text-xs text-gray-500" data-testid="article-caption"><T>{article.image_caption}</T>{article.image_credit ? ` / Foto: ${article.image_credit}` : ""}</figcaption>
        )}
      </figure>

      {/* body */}
      <div className="max-w-3xl mx-auto px-4 sm:px-6 nx-article-body" data-testid="article-body">
        {(article.content || []).map((b, i) => (
          <React.Fragment key={i}>
            <Block block={b} />
            {i === 2 && (article.content || []).length > 5 && <AdSlot slot="in_article" className="my-10 not-prose" />}
          </React.Fragment>
        ))}

        {/* gallery */}
        {article.gallery && article.gallery.length > 0 && (
          <div className="my-8" data-testid="article-gallery">
            <h3 className="font-bold text-nx-dark mb-3"><T>Galería</T></h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {article.gallery.map((g, i) => {
                const item = typeof g === "string" ? { url: g } : g;
                if (!item.url) return null;
                return (
                  <figure key={i}>
                    <SmartImage src={item.url} alt={item.alt || ""} w={640} sizes="(min-width: 768px) 384px, 100vw" className="w-full rounded-md aspect-video object-cover" />
                    {(item.caption || item.credit) && <figcaption className="mt-1.5 text-xs text-gray-500 italic"><T>{item.caption}</T>{item.credit ? ` · ${item.credit}` : ""}</figcaption>}
                  </figure>
                );
              })}
            </div>
          </div>
        )}

        {/* sources */}
        {article.sources && article.sources.length > 0 && (
          <div className="my-8">
            <h3 className="font-bold text-nx-dark mb-2"><T>Fuentes</T></h3>
            <ul className="list-disc pl-5 text-sm text-nx-blue space-y-1">
              {article.sources.map((s, i) => <li key={i}><a href={s} target="_blank" rel="noopener" className="hover:underline">{s}</a></li>)}
            </ul>
          </div>
        )}

        {/* tags */}
        {article.tags && article.tags.length > 0 && (
          <div className="flex items-center gap-2 flex-wrap my-8 pt-6 border-t border-gray-200">
            <Tag size={15} className="text-gray-400" />
            {article.tags.map((t) => (
              <Link key={t} to={`/buscar?q=${encodeURIComponent(t)}`} className="text-xs bg-nx-soft border border-gray-200 rounded-full px-3 py-1 text-gray-600 hover:border-nx-orange hover:text-nx-orange transition-colors">#{t}</Link>
            ))}
          </div>
        )}

        {/* author box */}
        {article.author_bio && (
          <div className="my-8 bg-nx-soft rounded-md p-5 flex gap-4">
            {article.author_avatar && <SmartImage src={article.author_avatar} alt={article.author} w={320} sizes="56px" className="w-14 h-14 rounded-full object-cover shrink-0" />}
            <div>
              <p className="font-bold text-nx-dark">{article.author}</p>
              <p className="text-xs text-nx-blue mb-1"><T>{article.author_role}</T></p>
              <p className="text-sm text-gray-600"><T>{article.author_bio}</T></p>
            </div>
          </div>
        )}

        {/* error / reply */}
        <div className="my-10 grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="border border-gray-200 rounded-md p-5" data-testid="found-error-box">
            <div className="flex items-center gap-2 mb-2"><AlertTriangle size={18} className="text-nx-orange" /><h3 className="font-bold text-nx-dark"><T>¿Encontraste un error?</T></h3></div>
            <p className="text-sm text-gray-600 mb-3"><T>En NEXODUM estamos comprometidos con la precisión. Podés comunicarte con nuestra redacción para solicitar una corrección.</T></p>
            <Link to="/contacto" className="text-sm font-bold text-nx-orange hover:underline"><T>Reportar corrección →</T></Link>
          </div>
          <div className="border border-gray-200 rounded-md p-5" data-testid="reply-box">
            <div className="flex items-center gap-2 mb-2"><MessageSquareReply size={18} className="text-nx-blue" /><h3 className="font-bold text-nx-dark"><T>Derecho a respuesta / réplica</T></h3></div>
            <p className="text-sm text-gray-600 mb-3"><T>Si sos aludido en esta nota, tenés derecho a solicitar una respuesta o réplica.</T></p>
            <Link to="/contacto" className="text-sm font-bold text-nx-blue hover:underline"><T>Ejercer derecho a réplica →</T></Link>
          </div>
        </div>
      </div>

      {/* related */}
      {data.related && data.related.length > 0 && (
        <section className="bg-nx-soft py-14 mt-10">
          <div className="max-w-container mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3 mb-8"><span className="w-1.5 h-7 rounded-sm" style={{ backgroundColor: meta?.color }} /><h2 className="font-serif font-black text-2xl text-nx-dark"><T>Noticias relacionadas</T></h2></div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-8">
              {data.related.map((a) => <NewsCard key={a.id} article={a} variant="grid" />)}
            </div>
          </div>
        </section>
      )}

      {/* latest */}
      {data.latest && data.latest.length > 0 && (
        <section className="max-w-container mx-auto px-4 sm:px-6 lg:px-8 py-14">
          <div className="flex items-center gap-3 mb-6"><span className="w-1.5 h-7 rounded-sm bg-nx-orange" /><h2 className="font-serif font-black text-2xl text-nx-dark"><T>Últimas noticias</T></h2></div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8">
            {data.latest.map((a) => <NewsCard key={a.id} article={a} variant="compact" />)}
          </div>
        </section>
      )}
    </div>
  );
}
