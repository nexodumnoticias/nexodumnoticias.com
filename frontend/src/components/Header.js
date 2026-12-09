import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, Search, X, Youtube, Instagram, Facebook, Twitter, Music2, Megaphone } from "lucide-react";
import Logo from "@/components/Logo";
import { NAV_ITEMS } from "@/lib/constants";
import { useSocials } from "@/lib/site";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";

const SOCIAL_ICONS = { youtube: Youtube, instagram: Instagram, facebook: Facebook, tiktok: Music2, x: Twitter };
const today = () => new Date().toLocaleDateString("es-AR", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "America/Argentina/Buenos_Aires" });

function SocialRow({ className = "", prefix = "social" }) {
  const socials = useSocials();
  return (
    <div className={`flex items-center gap-3 ${className}`}>
      {socials.map((s) => {
        const Icon = SOCIAL_ICONS[s.key];
        return (
          <a key={s.key} href={s.url} aria-label={s.name} data-testid={`${prefix}-${s.key}`} target="_blank" rel="noopener noreferrer"
            className="text-slate-400 hover:text-[#00D2FF] transition-colors"><Icon size={15} strokeWidth={1.8} /></a>
        );
      })}
    </div>
  );
}

const MOBILE_ORDER = ["instagram", "facebook", "youtube", "tiktok", "x"];

function SocialList() {
  const socials = [...useSocials()].sort((a, b) => MOBILE_ORDER.indexOf(a.key) - MOBILE_ORDER.indexOf(b.key));
  if (!socials.length) return null;
  return (
    <div className="px-5 py-4 border-b border-white/10" data-testid="mobile-socials">
      <p className="text-[10px] font-black uppercase tracking-[0.2em] text-slate-500 mb-3">Redes sociales</p>
      <div className="flex flex-wrap gap-2">
        {socials.map((s) => {
          const Icon = SOCIAL_ICONS[s.key];
          return (
            <a key={s.key} href={s.url} target="_blank" rel="noopener noreferrer" data-testid={`mobile-social-${s.key}`}
              className="inline-flex items-center gap-2 border border-white/15 hover:border-[#00D2FF] hover:text-[#00D2FF] text-slate-200 px-3 py-2 rounded-sm text-xs font-semibold transition-colors">
              <Icon size={15} strokeWidth={1.8} />{s.name}
            </a>
          );
        })}
      </div>
    </div>
  );
}

function LiveButton({ compact = false }) {
  return (
    <Link to="/en-vivo" data-testid={compact ? "header-en-vivo-mobile" : "header-en-vivo-link"}
      className="inline-flex items-center gap-2 bg-[#E50914] hover:bg-red-700 text-white px-3 py-1.5 rounded-sm transition-colors">
      <span className="nx-live-dot inline-block w-2 h-2 rounded-full bg-white" />
      <span className="text-[11px] font-black tracking-[0.16em]">EN VIVO{compact ? "" : " · NEXODUM TV"}</span>
    </Link>
  );
}

export default function Header() {
  const [searchOpen, setSearchOpen] = useState(false);
  const [q, setQ] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const submitSearch = (e) => {
    e.preventDefault();
    if (q.trim()) { navigate(`/buscar?q=${encodeURIComponent(q.trim())}`); setSearchOpen(false); setQ(""); }
  };
  const isActive = (path) => (path === "/" ? location.pathname === "/" : location.pathname.startsWith(path));
  const slug = (p) => (p === "/" ? "inicio" : p.slice(1));

  return (
    <header className="sticky top-0 z-50 bg-nx-dark border-b border-white/10" data-testid="site-header">
      <div className="hidden md:block bg-nx-black border-b border-white/5">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-9 text-[11px] tracking-wider text-slate-400">
          <span className="capitalize" data-testid="header-date">{today()}</span>
          <div className="flex items-center gap-5">
            <span className="hidden lg:inline uppercase tracking-[0.2em] text-slate-500">Medio de comunicación independiente</span>
            <SocialRow />
          </div>
        </div>
      </div>

      <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 md:h-[78px] gap-4">
          <Link to="/" data-testid="header-home-link"><Logo /></Link>
          <div className="flex items-center gap-2 md:gap-3">
            <div className="hidden md:block"><LiveButton /></div>
            <div className="md:hidden"><LiveButton compact /></div>
            <Link to="/anuncia" data-testid="header-anuncia-link"
              className="hidden lg:inline-flex items-center gap-1.5 border border-[#D4AF37]/50 text-[#D4AF37] hover:bg-[#D4AF37] hover:text-nx-dark px-3 py-1.5 rounded-sm text-[11px] font-bold tracking-[0.16em] transition-colors">
              <Megaphone size={13} /> ANUNCIÁ
            </Link>
            <button onClick={() => setSearchOpen((v) => !v)} data-testid="search-toggle" aria-label="Buscar"
              className="p-2 text-slate-300 hover:text-[#00D2FF] transition-colors">{searchOpen ? <X size={20} /> : <Search size={20} />}</button>
            <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
              <SheetTrigger asChild>
                <button className="lg:hidden p-2 text-slate-300 hover:text-[#00D2FF]" aria-label="Menú" data-testid="mobile-menu-toggle"><Menu size={22} /></button>
              </SheetTrigger>
              <SheetContent side="right" className="bg-nx-dark border-white/10 text-white w-[300px] p-0 overflow-y-auto">
                <div className="p-5 border-b border-white/10"><Logo /></div>
                <SocialList />
                <nav className="flex flex-col p-2">
                  {[...NAV_ITEMS, { label: "NEXODUM TV", path: "/en-vivo" }, { label: "ANUNCIÁ EN NEXODUM", path: "/anuncia" }, { label: "CONTACTO", path: "/contacto" }].map((item) => (
                    <Link key={item.path} to={item.path} onClick={() => setMobileOpen(false)} data-testid={`mobile-nav-${slug(item.path)}`}
                      className={`px-4 py-3 text-sm tracking-wide font-medium border-b border-white/5 transition-colors ${isActive(item.path) ? "text-nx-orange" : "text-slate-200 hover:text-nx-orange"}`}>
                      {item.label}
                    </Link>
                  ))}
                </nav>
              </SheetContent>
            </Sheet>
          </div>
        </div>
        {searchOpen && (
          <form onSubmit={submitSearch} className="pb-3 nx-fade-up" data-testid="search-form">
            <div className="flex items-center gap-2 bg-white/10 rounded-sm px-3 py-2.5">
              <Search size={18} className="text-slate-400" />
              <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} data-testid="search-input" placeholder="Buscar noticias, temas, autores…"
                className="flex-1 bg-transparent text-white placeholder-slate-400 outline-none text-sm" />
              <button type="submit" data-testid="search-submit" className="text-xs font-bold uppercase tracking-wider text-[#00D2FF] hover:text-white">Buscar</button>
            </div>
          </form>
        )}
      </div>

      <nav className="hidden lg:block border-t border-white/5">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8">
          <ul className="flex items-center gap-0.5 h-11">
            {NAV_ITEMS.map((item) => (
              <li key={item.path}>
                <Link to={item.path} data-testid={`nav-${slug(item.path)}`}
                  className={`relative px-3 py-2 text-[12px] font-bold tracking-[0.08em] transition-colors ${isActive(item.path) ? "text-white" : "text-slate-300 hover:text-white"}`}>
                  {item.label}
                  <span className={`absolute left-3 right-3 -bottom-[1px] h-0.5 bg-nx-orange transition-transform origin-left ${isActive(item.path) ? "scale-x-100" : "scale-x-0"}`} />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </nav>
    </header>
  );
}
