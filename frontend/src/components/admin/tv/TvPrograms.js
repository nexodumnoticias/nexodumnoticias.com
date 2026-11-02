import React, { useState } from "react";
import { Plus } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { useAuth } from "@/context/AuthContext";
import ImageUploader from "@/components/admin/ImageUploader";
import { GENRES } from "@/lib/tv";
import useTvCollection from "@/components/admin/tv/useTvCollection";
import TvItemActions, { StatusPill } from "@/components/admin/tv/TvItemActions";
import TvFormDialog from "@/components/admin/tv/TvFormDialog";

const empty = { name: "", description: "", genre: "noticiero", host: "", image: "", language: "es", assigned_to: [] };

export function GenreSelect({ value, onChange, testid }) {
  return (
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger className="mt-1.5" data-testid={testid}><SelectValue /></SelectTrigger>
      <SelectContent>{Object.entries(GENRES).map(([k, l]) => <SelectItem key={k} value={k}>{l}</SelectItem>)}</SelectContent>
    </Select>
  );
}

export default function TvPrograms() {
  const { can } = useAuth();
  const { items, save, action } = useTvCollection("programs");
  const [open, setOpen] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(empty);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const openNew = () => { setEditId(null); setForm(empty); setOpen(true); };
  const openEdit = (p) => { setEditId(p.id); setForm({ ...empty, ...p }); setOpen(true); };
  const onSave = async (submit) => { if (await save(form, editId, submit)) setOpen(false); };

  return (
    <div data-testid="tv-programs-admin">
      <div className="flex justify-between items-center mb-4">
        <p className="text-sm text-gray-500">Espacios de NEXODUM TV: noticieros, entrevistas, informes, documentales y coberturas.</p>
        {can("tv_prepare") && <button onClick={openNew} data-testid="tv-program-new" className="flex items-center gap-2 bg-nx-orange text-white px-4 py-2 rounded-md text-sm font-semibold"><Plus size={16} />Nuevo programa</button>}
      </div>
      <div className="bg-white rounded-lg border overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500"><tr><th className="px-4 py-3">Programa</th><th className="px-4 py-3">Género</th><th className="px-4 py-3">Conducción</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3" /></tr></thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id} className="border-t" data-testid={`tv-program-row-${p.id}`}>
                <td className="px-4 py-3 font-semibold text-nx-dark">{p.name}<p className="text-xs text-gray-400 font-normal">{p.description}</p></td>
                <td className="px-4 py-3">{GENRES[p.genre] || p.genre}</td>
                <td className="px-4 py-3">{p.host || "—"}</td>
                <td className="px-4 py-3"><StatusPill status={p.status} note={p.review_note} /></td>
                <td className="px-4 py-3"><TvItemActions item={p} onEdit={openEdit} onAction={action} prefix="tv-program" /></td>
              </tr>
            ))}
            {!items.length && <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-400">Sin programas.</td></tr>}
          </tbody>
        </table>
      </div>
      <TvFormDialog open={open} onOpenChange={setOpen} title={editId ? "Editar programa" : "Nuevo programa"} editing={!!editId} onSave={onSave} testid="tv-program-dialog">
        <div><Label>Nombre</Label><Input className="mt-1.5" value={form.name} onChange={(e) => set("name", e.target.value)} data-testid="tv-program-name" /></div>
        <div><Label>Descripción</Label><Textarea className="mt-1.5" value={form.description} onChange={(e) => set("description", e.target.value)} data-testid="tv-program-description" /></div>
        <div className="grid grid-cols-2 gap-4">
          <div><Label>Género</Label><GenreSelect value={form.genre} onChange={(v) => set("genre", v)} testid="tv-program-genre" /></div>
          <div><Label>Conducción</Label><Input className="mt-1.5" value={form.host} onChange={(e) => set("host", e.target.value)} data-testid="tv-program-host" /></div>
        </div>
        <ImageUploader value={form.image} onChange={(v) => set("image", v)} label="Imagen del programa" testid="tv-program-image" compact />
      </TvFormDialog>
    </div>
  );
}
