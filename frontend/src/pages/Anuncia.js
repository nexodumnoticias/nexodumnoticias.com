import React, { useState } from "react";
import { Megaphone, Monitor, Smartphone, LayoutTemplate, Newspaper, Tv, Handshake, Send, Check } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import useSeo from "@/hooks/useSeo";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Checkbox } from "@/components/ui/checkbox";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const FORMATS = [
  { icon: LayoutTemplate, name: "Leaderboard superior", size: "970x90 · 728x90 · móvil 320x100", where: "Debajo del encabezado de la portada" },
  { icon: Monitor, name: "Billboard central", size: "970x250 · móvil 320x100", where: "Entre secciones de la portada, alto impacto" },
  { icon: Smartphone, name: "Robapáginas", size: "300x250 · 300x600", where: "Columna lateral junto a «Lo último»" },
  { icon: Newspaper, name: "Dentro de la nota", size: "300x250", where: "En el cuerpo de las noticias, sin interrumpir la lectura" },
  { icon: Tv, name: "NEXODUM TV", size: "Placas y menciones", where: "Patrocinio de programas y coberturas audiovisuales" },
  { icon: Handshake, name: "Contenido de marca", size: "Notas y especiales", where: "Identificado como contenido patrocinado, con criterio editorial" },
];
const PRINCIPLES = ["Avisos siempre identificados como «Publicidad»", "Sin ventanas emergentes ni formatos invasivos", "Separación clara entre información y publicidad", "Diseño adaptado a celulares, tablets y computadoras"];

function AdvertiseForm() {
  const [f, setF] = useState({ nombre: "", empresa: "", email: "", telefono: "", formato: "", mensaje: "", acepta_privacidad: false });
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e?.target ? e.target.value : e });
  const submit = async (e) => {
    e.preventDefault();
    setSending(true);
    try { const r = await api.post("/advertise", f); setDone(r.data.message); }
    catch (err) { toast.error(formatApiErrorDetail(err.response?.data?.detail) || "No se pudo enviar la consulta"); }
    finally { setSending(false); }
  };
  if (done) return <div className="bg-white border border-slate-200 p-8 text-center" data-testid="advertise-success"><Check className="mx-auto text-emerald-600" size={36} /><p className="mt-3 font-serif text-xl text-nx-dark">{done}</p></div>;
  return (
    <form onSubmit={submit} className="bg-white border border-slate-200 p-6 md:p-8 grid grid-cols-1 sm:grid-cols-2 gap-4" data-testid="advertise-form">
      <Input required placeholder="Nombre y apellido" value={f.nombre} onChange={set("nombre")} data-testid="advertise-nombre" />
      <Input placeholder="Empresa o marca" value={f.empresa} onChange={set("empresa")} data-testid="advertise-empresa" />
      <Input required type="email" placeholder="Correo electrónico" value={f.email} onChange={set("email")} data-testid="advertise-email" />
      <Input placeholder="Teléfono (opcional)" value={f.telefono} onChange={set("telefono")} data-testid="advertise-telefono" />
      <div className="sm:col-span-2">
        <Select value={f.formato} onValueChange={set("formato")}>
          <SelectTrigger data-testid="advertise-formato"><SelectValue placeholder="Formato de interés" /></SelectTrigger>
          <SelectContent>{[...FORMATS.map((x) => x.name), "Campaña integral", "Otro"].map((n) => <SelectItem key={n} value={n}>{n}</SelectItem>)}</SelectContent>
        </Select>
      </div>
      <Textarea required rows={5} className="sm:col-span-2" placeholder="Contanos sobre tu marca, el público al que querés llegar y las fechas de la campaña" value={f.mensaje} onChange={set("mensaje")} data-testid="advertise-mensaje" />
      <label className="sm:col-span-2 flex items-start gap-2 text-xs text-slate-600">
        <Checkbox checked={f.acepta_privacidad} onCheckedChange={(v) => setF({ ...f, acepta_privacidad: !!v })} data-testid="advertise-privacidad" />
        Acepto que NEXODUM use estos datos solo para responder esta consulta comercial.
      </label>
      <button type="submit" disabled={sending || !f.acepta_privacidad} data-testid="advertise-submit"
        className="sm:col-span-2 inline-flex items-center justify-center gap-2 bg-nx-dark hover:bg-nx-orange disabled:opacity-50 text-white px-6 py-3 text-xs font-black uppercase tracking-[0.18em] transition-colors">
        <Send size={15} /> {sending ? "Enviando…" : "Enviar consulta"}
      </button>
    </form>
  );
}

export default function Anuncia() {
  useSeo({ title: "Anunciá en NEXODUM", description: "Formatos publicitarios de NEXODUM Noticias y NEXODUM TV para marcas, instituciones y emprendimientos." });
  return (
    <div data-testid="anuncia-page">
      <section className="bg-nx-dark text-white relative overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-[3px]" style={{ background: "linear-gradient(90deg,#00D2FF,#E6007A,#D4AF37)" }} />
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-16 md:py-24 grid lg:grid-cols-12 gap-10 items-end">
          <div className="lg:col-span-8">
            <p className="inline-flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.22em] text-[#D4AF37]"><Megaphone size={14} /> Espacios comerciales</p>
            <h1 className="mt-4 font-serif font-black text-4xl sm:text-5xl lg:text-6xl leading-[1.05]">Anunciá en NEXODUM</h1>
            <p className="mt-5 text-base md:text-lg text-slate-300 max-w-2xl">Conectá tu marca con lectores que buscan periodismo independiente sobre Argentina y el mundo, en la web y en NEXODUM TV.</p>
          </div>
          <ul className="lg:col-span-4 space-y-2.5">
            {PRINCIPLES.map((p) => <li key={p} className="flex gap-2 text-sm text-slate-300"><Check size={16} className="text-[#00D2FF] shrink-0 mt-0.5" />{p}</li>)}
          </ul>
        </div>
      </section>
      <section className="max-w-[1440px] mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <h2 className="font-serif font-black text-3xl text-nx-dark border-t-[3px] border-nx-dark pt-3 mb-8">Formatos disponibles</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-px bg-slate-200 border border-slate-200">
          {FORMATS.map(({ icon: Icon, name, size, where }) => (
            <div key={name} className="bg-white p-6 hover:bg-[#F8F9FA] transition-colors" data-testid={`advertise-format-${name.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
              <Icon size={24} className="text-nx-orange" strokeWidth={1.6} />
              <h3 className="mt-4 font-serif font-bold text-xl text-nx-dark">{name}</h3>
              <p className="mt-1 text-xs font-bold uppercase tracking-wider text-[#B8962E]">{size}</p>
              <p className="mt-2 text-sm text-slate-600">{where}</p>
            </div>
          ))}
        </div>
      </section>
      <section className="bg-[#F8F9FA] py-16">
        <div className="max-w-4xl mx-auto px-4 sm:px-6">
          <h2 className="font-serif font-black text-3xl text-nx-dark">Pedí una propuesta</h2>
          <p className="mt-2 text-slate-600 mb-8">Te enviamos formatos, disponibilidad y tarifas según tu campaña.</p>
          <AdvertiseForm />
        </div>
      </section>
    </div>
  );
}
