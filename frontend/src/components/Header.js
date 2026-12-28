import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, Search, X, Youtube, Instagram, Facebook, Twitter, Music2, ChevronDown, Radio, Globe2 } from "lucide-react";
import Logo from "@/components/Logo";
import { NAV_ITEMS } from "@/lib/constants";
import { useSocials } from "@/lib/site";
import { useLanguage, T } from "@/context/LanguageContext";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";

const SOCIAL_ICONS = { youtube: Youtube, instagram: Instagram, facebook: Facebook, tiktok: Music2, x: Twitter };
const PRIMARY = ["/argentina", "/actualidad", "/culturas", "/sociedad", "/mundo", "/opinion"];
const EXTRA = [...NAV_ITEMS.filter((i) => i.path !== "/" && !PRIMARY.includes(i.path)), { label: "NEXODUM TV", path: "/en-vivo" }, { label: "ANUNCIÁ EN NEXODUM", path: "/anuncia" }];
const MOBILE_ORDER = ["instagram", "facebook", "youtube", "tiktok", "x"];
const slug = (p) => (p === "/" ? "inicio" : p.slice(1));

function LanguageSwitch() {
  const { language, selectLanguage } = useLanguage();
  return (
    <div className="nx-language-switch" role="group" aria-label="Idioma / Language" data-testid="language-switch">
      <Globe2 size={15} aria-hidden="true" />
      <button type="button" aria-pressed={language === "es"} onClick={() => selectLanguage("es")} aria-label="Español">ES</button>
      <button type="button" aria-pressed={language === "en"} onClick={() => selectLanguage("en")} aria-label="English">EN</button>
    </div>
  );
}

function SocialList() {
  const socials = [...useSocials()].sort((a, b) => MOBILE_ORDER.indexOf(a.key) - MOBILE_ORDER.indexOf(b.key));
  if (!socials.length) return null;
  return (
    <div className="px-5 py-4 border-b border-white/10" data-testid="mobile-socials">
      <p className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-300 mb-3"><T>Redes sociales</T></p>
      <div className="flex flex-wrap gap-2">
        {socials.map((s) => {
          const Icon = SOCIAL_ICONS[s.key];
          if (!Icon) return null;
          return <a key={s.key} href={s.url} target="_blank" rel="noopener noreferrer" data-testid={`mobile-social-${s.key}`}
            className="inline-flex items-center gap-2 border border-white/15 hover:border-[#00D2FF] hover:text-[#00D2FF] text-slate-200 px-3 py-2 rounded-sm text-xs font-semibold transition-colors"><Icon size={15} strokeWidth={1.8} />{s.name}</a>;
        })}
      </div>
    </div>
  );
}

function MobileMenu({ open, setOpen, isActive }) {
  const { t } = useLanguage();
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <button type="button" className="nx-menu-toggle lg:hidden" aria-label={t("Menú")} data-testid="mobile-menu-toggle"><Menu size={23} /></button>
      </SheetTrigger>
      <SheetContent side="left" className="bg-nx-dark border-white/10 text-white w-[300px] p-0 overflow-y-auto">
        <div className="p-5 border-b border-white/10"><Link to="/" onClick={() => setOpen(false)}><Logo /></Link></div>
        <SocialList />
        <nav className="flex flex-col p-2">
          {[...NAV_ITEMS, { label: "NEXODUM TV", path: "/en-vivo" }, { label: "ANUNCIÁ EN NEXODUM", path: "/anuncia" }, { label: "CONTACTO", path: "/contacto" }].map((item) => (
            <Link key={item.path} to={item.path} onClick={() => setOpen(false)} aria-current={isActive(item.path) ? "page" : undefined} data-testid={`mobile-nav-${slug(item.path)}`}
              className={`px-4 py-3 text-sm tracking-wide font-medium border-b border-white/5 transition-colors ${isActive(item.path) ? "text-nx-orange" : "text-slate-200 hover:text-nx-orange"}`}><T>{item.label}</T></Link>
          ))}
        </nav>
      </SheetContent>
    </Sheet>
  );
}

export default function Header() {
  const { language, t } = useLanguage();
  const [searchOpen, setSearchOpen] = useState(false);
  const [q, setQ] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const submitSearch = (e) => {
    e.preventDefault();
    if (q.trim()) { navigate(`/buscar?q=${encodeURIComponent(q.trim())}`); setSearchOpen(false); setQ(""); }
  };
  const isActive = (path) => (path === "/" ? location.pathname === "/" : location.pathname === path || location.pathname.startsWith(path + "/"));
  const primary = NAV_ITEMS.filter((i) => PRIMARY.includes(i.path));
  const date = new Intl.DateTimeFormat(language === "en" ? "en-US" : "es-AR",
    { weekday: "long", month: "long", day: "numeric", year: "numeric", timeZone: "America/Argentina/Buenos_Aires" }).format(new Date());
  return (
    <header className="nx-site-header" data-testid="site-header">
      <div className="nx-topline">
        <div className="nx-news-container nx-topline-inner">
          <time>{date}</time>
          <div className="nx-topline-right">
            <Link className="nx-contact-link" to="/quienes-somos"><T>Quiénes somos</T></Link>
            <Link className="nx-contact-link" to="/contacto"><T>Contacto</T></Link>
            <LanguageSwitch />
          </div>
        </div>
      </div>
      <div className="nx-masthead">
        <div className="nx-news-container nx-masthead-inner">
          <div className="nx-brand-left">
            <MobileMenu open={mobileOpen} setOpen={setMobileOpen} isActive={isActive} />
            <Link to="/" data-testid="header-home-link" aria-label="NEXODUM Noticias"><Logo variant="masthead" /></Link>
          </div>
          <div className="nx-edition"><span className="nx-edition-line" /><span><T>Edición internacional</T></span></div>
          <Link to="/en-vivo" className="nx-tv-cta" data-testid="masthead-tv-link"><Radio size={17} /> NEXODUM TV</Link>
        </div>
      </div>
      <div className="nx-navshell">
        <div className="nx-news-container nx-nav-inner">
          <nav className="nx-main-nav" data-testid="desktop-nav" aria-label={t("Secciones")}>
            <Link to="/" aria-current={isActive("/") ? "page" : undefined} data-testid="nav-inicio"><T>INICIO</T></Link>
            {primary.map((item) => (
              <Link key={item.path} to={item.path} aria-current={isActive(item.path) ? "page" : undefined} data-testid={`nav-${slug(item.path)}`}><T>{item.label}</T></Link>
            ))}
            <DropdownMenu>
              <DropdownMenuTrigger className="nx-more" data-testid="nav-more"><T>MÁS</T> <ChevronDown size={14} /></DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                {EXTRA.map((i) => (
                  <DropdownMenuItem key={i.path} asChild><Link to={i.path} data-testid={`nav-more-${slug(i.path)}`} className="text-xs font-semibold tracking-wide"><T>{i.label}</T></Link></DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </nav>
          <button type="button" onClick={() => setSearchOpen((v) => !v)} aria-expanded={searchOpen} data-testid="search-toggle" aria-label={t("Buscar")} className="nx-search-toggle">{searchOpen ? <X size={21} /> : <Search size={21} />}</button>
        </div>
        {searchOpen && <form onSubmit={submitSearch} className="nx-news-container nx-search-form" data-testid="search-form">
          <div><Search size={17} /><input autoFocus type="search" value={q} onChange={(e) => setQ(e.target.value)} data-testid="search-input" placeholder={t("Buscar noticias, temas, autores…")} aria-label={t("Buscar")} />
            <button type="submit" data-testid="search-submit"><T>Buscar</T></button></div>
        </form>}
      </div>
    </header>
  );
}
