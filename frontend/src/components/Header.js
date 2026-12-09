import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, Search, X, Youtube, Instagram, Facebook, Twitter, Music2, ChevronDown } from "lucide-react";
import Logo from "@/components/Logo";
import { NAV_ITEMS } from "@/lib/constants";
import { useSocials } from "@/lib/site";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";

const SOCIAL_ICONS = { youtube: Youtube, instagram: Instagram, facebook: Facebook, tiktok: Music2, x: Twitter };
const PRIMARY = ["/argentina", "/actualidad", "/culturas", "/sociedad", "/mundo", "/opinion"];
const EXTRA = [...NAV_ITEMS.filter((i) => i.path !== "/" && !PRIMARY.includes(i.path)), { label: "NEXODUM TV", path: "/en-vivo" }, { label: "ANUNCIÁ EN NEXODUM", path: "/anuncia" }];
const MOBILE_ORDER = ["instagram", "facebook", "youtube", "tiktok", "x"];
const slug = (p) => (p === "/" ? "inicio" : p.slice(1));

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

function MobileMenu({ open, setOpen, isActive }) {
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <button className="lg:hidden p-2 -ml-2 text-slate-200 hover:text-white" aria-label="Menú" data-testid="mobile-menu-toggle"><Menu size={22} /></button>
      </SheetTrigger>
      <SheetContent side="left" className="bg-nx-dark border-white/10 text-white w-[300px] p-0 overflow-y-auto">
        <div className="p-5 border-b border-white/10"><Logo /></div>
        <SocialList />
        <nav className="flex flex-col p-2">
          {[...NAV_ITEMS, { label: "NEXODUM TV", path: "/en-vivo" }, { label: "ANUNCIÁ EN NEXODUM", path: "/anuncia" }, { label: "CONTACTO", path: "/contacto" }].map((item) => (
            <Link key={item.path} to={item.path} onClick={() => setOpen(false)} data-testid={`mobile-nav-${slug(item.path)}`}
              className={`px-4 py-3 text-sm tracking-wide font-medium border-b border-white/5 transition-colors ${isActive(item.path) ? "text-nx-orange" : "text-slate-200 hover:text-nx-orange"}`}>
              {item.label}
            </Link>
          ))}
        </nav>
      </SheetContent>
    </Sheet>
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
  const primary = NAV_ITEMS.filter((i) => PRIMARY.includes(i.path));

  return (
    <header className="sticky top-0 z-50 bg-nx-dark border-b border-white/10" data-testid="site-header">
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-14 md:h-[72px] gap-4">
          <MobileMenu open={mobileOpen} setOpen={setMobileOpen} isActive={isActive} />
          <Link to="/" data-testid="header-home-link" className="lg:mr-auto"><Logo /></Link>
          <nav className="hidden lg:flex items-center gap-1" data-testid="desktop-nav">
            {primary.map((item) => (
              <Link key={item.path} to={item.path} data-testid={`nav-${slug(item.path)}`}
                className={`relative px-3 py-2 text-[13px] font-bold tracking-[0.06em] transition-colors ${isActive(item.path) ? "text-white" : "text-slate-300 hover:text-white"}`}>
                {item.label}
                <span className={`absolute left-3 right-3 -bottom-0.5 h-0.5 bg-[#E50914] transition-transform origin-left ${isActive(item.path) ? "scale-x-100" : "scale-x-0"}`} />
              </Link>
            ))}
            <DropdownMenu>
              <DropdownMenuTrigger className="inline-flex items-center gap-1 px-3 py-2 text-[13px] font-bold tracking-[0.06em] text-slate-300 hover:text-white outline-none" data-testid="nav-more">
                MÁS <ChevronDown size={14} />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                {EXTRA.map((i) => (
                  <DropdownMenuItem key={i.path} asChild><Link to={i.path} data-testid={`nav-more-${slug(i.path)}`} className="text-xs font-semibold tracking-wide">{i.label}</Link></DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </nav>
          <button onClick={() => setSearchOpen((v) => !v)} data-testid="search-toggle" aria-label="Buscar"
            className="p-2 -mr-2 lg:ml-2 text-slate-200 hover:text-white transition-colors">{searchOpen ? <X size={20} /> : <Search size={20} />}</button>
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
    </header>
  );
}
