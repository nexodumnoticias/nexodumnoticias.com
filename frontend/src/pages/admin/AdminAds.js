import React, { useCallback, useEffect, useState } from "react";
import { Plus, Pencil, Trash2, MousePointerClick, Save } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import AdminLayout from "@/components/admin/AdminLayout";
import ImageUploader from "@/components/admin/ImageUploader";
import { imgSrc } from "@/lib/img";
import { SLOT_FORMATS } from "@/lib/ads";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const EMPTY = { slot: "leaderboard_top", advertiser: "", image: "", image_mobile: "", link: "", alt: "", starts_at: "", ends_at: "", active: true, weight: 1 };
const toLocal = (iso) => (iso ? iso.slice(0, 16) : "");
const fromLocal = (v) => (v ? new Date(v).toISOString() : "");
const err = (e) => toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Error");

function BannerDialog({ banner, slots, onClose, onSaved }) {
  const [f, setF] = useState(banner);
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const save = async () => {
    try {
      const body = { ...f, starts_at: fromLocal(f.starts_at), ends_at: fromLocal(f.ends_at) };
      if (f.id) await api.put(`/admin/ads/banners/${f.id}`, body); else await api.post("/admin/ads/banners", body);
      toast.success("Aviso guardado"); onSaved();
    } catch (e) { err(e); }
  };
  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" data-testid="ad-banner-dialog">
        <DialogHeader><DialogTitle>{f.id ? "Editar aviso" : "Nuevo aviso"}</DialogTitle></DialogHeader>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <label className="text-xs font-semibold text-gray-600">Espacio</label>
            <Select value={f.slot} onValueChange={(v) => set("slot", v)}>
              <SelectTrigger data-testid="ad-form-slot"><SelectValue /></SelectTrigger>
              <SelectContent>{Object.entries(slots).map(([k, v]) => <SelectItem key={k} value={k}>{v}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <Input placeholder="Anunciante" value={f.advertiser} onChange={(e) => set("advertiser", e.target.value)} data-testid="ad-form-advertiser" />
          <Input placeholder="Enlace de destino (https://…)" value={f.link} onChange={(e) => set("link", e.target.value)} data-testid="ad-form-link" />
          <div className="sm:col-span-2"><ImageUploader value={f.image} onChange={(v) => set("image", v)} label={`Imagen escritorio (${SLOT_FORMATS[f.slot]?.desktop})`} testid="ad-form-image" compact /></div>
          <div className="sm:col-span-2"><ImageUploader value={f.image_mobile} onChange={(v) => set("image_mobile", v)} label={`Imagen móvil, opcional (${SLOT_FORMATS[f.slot]?.mobile})`} testid="ad-form-image-mobile" compact /></div>
          <Input placeholder="Texto alternativo" value={f.alt} onChange={(e) => set("alt", e.target.value)} data-testid="ad-form-alt" />
          <Input type="number" min={1} max={10} value={f.weight} onChange={(e) => set("weight", Number(e.target.value) || 1)} data-testid="ad-form-weight" title="Peso de rotación (1–10)" />
          <div><label className="text-xs font-semibold text-gray-600">Desde</label><Input type="datetime-local" value={toLocal(f.starts_at)} onChange={(e) => set("starts_at", e.target.value)} data-testid="ad-form-starts" /></div>
          <div><label className="text-xs font-semibold text-gray-600">Hasta</label><Input type="datetime-local" value={toLocal(f.ends_at)} onChange={(e) => set("ends_at", e.target.value)} data-testid="ad-form-ends" /></div>
          <label className="flex items-center gap-2 text-sm"><Switch checked={f.active} onCheckedChange={(v) => set("active", v)} data-testid="ad-form-active" /> Activo</label>
        </div>
        <button onClick={save} disabled={!f.advertiser || !f.image} data-testid="ad-form-save"
          className="mt-4 inline-flex items-center gap-2 bg-nx-dark hover:bg-nx-orange disabled:opacity-50 text-white px-5 py-2.5 rounded-md text-sm font-semibold"><Save size={15} />Guardar</button>
      </DialogContent>
    </Dialog>
  );
}

function AdSenseSettings({ settings, slots, onSaved, canAdmin }) {
  const [f, setF] = useState(settings);
  useEffect(() => setF(settings), [settings]);
  const save = async (patch) => {
    const next = { ...f, ...patch };
    try { await api.put("/admin/ads/settings", next); setF(next); toast.success("Configuración guardada"); onSaved(); } catch (e) { err(e); }
  };
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-5" data-testid="ad-settings">
      <h2 className="font-bold text-nx-dark">Google AdSense y avisos institucionales</h2>
      <p className="text-xs text-gray-500 mt-1">AdSense solo se muestra cuando la cuenta está aprobada, el ID está cargado y el interruptor está activo. Los banners propios siempre tienen prioridad.</p>
      <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
        <Input disabled={!canAdmin} placeholder="ca-pub-XXXXXXXXXXXXXXXX" value={f.adsense_client || ""} onChange={(e) => setF({ ...f, adsense_client: e.target.value })} data-testid="ad-settings-client" />
        <label className="flex items-center gap-2 text-sm"><Switch disabled={!canAdmin} checked={!!f.adsense_enabled} onCheckedChange={(v) => save({ adsense_enabled: v })} data-testid="ad-settings-enabled" /> AdSense activo</label>
        {Object.keys(slots).map((k) => (
          <Input key={k} disabled={!canAdmin} placeholder={`ID de bloque · ${SLOT_FORMATS[k]?.label}`} value={f.adsense_slots?.[k] || ""}
            onChange={(e) => setF({ ...f, adsense_slots: { ...(f.adsense_slots || {}), [k]: e.target.value } })} data-testid={`ad-settings-slot-${k}`} />
        ))}
        <label className="flex items-center gap-2 text-sm"><Switch disabled={!canAdmin} checked={f.house_ads !== false} onCheckedChange={(v) => save({ house_ads: v })} data-testid="ad-settings-house" /> Mostrar «Anunciá aquí» en espacios libres</label>
      </div>
      {canAdmin && <button onClick={() => save({})} data-testid="ad-settings-save" className="mt-4 inline-flex items-center gap-2 border border-gray-300 hover:bg-gray-50 px-4 py-2 rounded-md text-sm font-semibold"><Save size={14} />Guardar IDs</button>}
    </div>
  );
}

export default function AdminAds() {
  const { can } = useAuth();
  const [data, setData] = useState(null);
  const [edit, setEdit] = useState(null);
  const load = useCallback(() => api.get("/admin/ads").then((r) => setData(r.data)).catch(err), []);
  useEffect(() => { load(); }, [load]);
  const remove = async (b) => {
    if (!window.confirm(`¿Eliminar el aviso de ${b.advertiser}?`)) return;
    try { await api.delete(`/admin/ads/banners/${b.id}`); toast.success("Aviso eliminado"); load(); } catch (e) { err(e); }
  };
  if (!data) return <AdminLayout title="Publicidad"><p className="text-gray-500">Cargando…</p></AdminLayout>;
  return (
    <AdminLayout title="Publicidad">
      <div className="flex items-center justify-between mb-5">
        <p className="text-sm text-gray-500">Banners propios por espacio, con fechas de vigencia y conteo de clics.</p>
        <button onClick={() => setEdit(EMPTY)} data-testid="ad-new-btn" className="inline-flex items-center gap-2 bg-nx-orange hover:bg-orange-600 text-white px-4 py-2 rounded-md text-sm font-semibold"><Plus size={16} />Nuevo aviso</button>
      </div>
      <div className="bg-white border border-gray-200 rounded-lg divide-y" data-testid="ad-banner-list">
        {data.banners.length === 0 && <p className="p-6 text-sm text-gray-500" data-testid="ad-banner-empty">Todavía no hay avisos cargados. Los espacios libres muestran «Anunciá en NEXODUM».</p>}
        {data.banners.map((b) => (
          <div key={b.id} className="p-4 flex flex-col sm:flex-row sm:items-center gap-4" data-testid={`ad-banner-row-${b.id}`}>
            <img src={imgSrc(b.image, 320)} alt={b.alt || b.advertiser} className="w-40 h-16 object-contain bg-gray-50 border rounded" />
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-nx-dark">{b.advertiser} {!b.active && <span className="ml-2 text-[10px] uppercase bg-gray-200 text-gray-600 px-1.5 py-0.5 rounded">Inactivo</span>}</p>
              <p className="text-xs text-gray-500">{data.slots[b.slot]} · {b.starts_at ? new Date(b.starts_at).toLocaleDateString("es-AR") : "sin inicio"} → {b.ends_at ? new Date(b.ends_at).toLocaleDateString("es-AR") : "sin fin"}</p>
            </div>
            <span className="inline-flex items-center gap-1 text-xs text-gray-600" data-testid={`ad-banner-clicks-${b.id}`}><MousePointerClick size={14} />{b.clicks || 0} clics</span>
            <div className="flex gap-1">
              <button onClick={() => setEdit(b)} className="p-2 hover:bg-gray-100 rounded" aria-label="Editar" data-testid={`ad-banner-edit-${b.id}`}><Pencil size={15} /></button>
              <button onClick={() => remove(b)} className="p-2 hover:bg-red-50 text-red-600 rounded" aria-label="Eliminar" data-testid={`ad-banner-delete-${b.id}`}><Trash2 size={15} /></button>
            </div>
          </div>
        ))}
      </div>
      <div className="mt-6"><AdSenseSettings settings={data.settings} slots={data.slots} onSaved={load} canAdmin={can("ads_admin")} /></div>
      {edit && <BannerDialog banner={edit} slots={data.slots} onClose={() => setEdit(null)} onSaved={() => { setEdit(null); load(); }} />}
    </AdminLayout>
  );
}
