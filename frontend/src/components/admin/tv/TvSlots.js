import React, { useState } from "react";
import { Plus, Radio, Film } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { useAuth } from "@/context/AuthContext";
import { WEEKDAYS } from "@/lib/tv";
import useTvCollection from "@/components/admin/tv/useTvCollection";
import TvItemActions, { StatusPill } from "@/components/admin/tv/TvItemActions";
import TvFormDialog from "@/components/admin/tv/TvFormDialog";

const empty = { program_id: "", title: "", kind: "vod", weekday: 0, date: "", start: "20:00", duration_min: 60, video_id: "",
  live_source_type: "youtube", live_url: "", origin: "", notes: "", assigned_to: [] };

function Pick({ value, onChange, options, testid, placeholder }) {
  return (
    <Select value={value === "" ? "none" : String(value)} onValueChange={(v) => onChange(v === "none" ? "" : v)}>
      <SelectTrigger className="mt-1.5" data-testid={testid}><SelectValue placeholder={placeholder} /></SelectTrigger>
      <SelectContent>{placeholder && <SelectItem value="none">{placeholder}</SelectItem>}{options.map(([k, l]) => <SelectItem key={k} value={String(k)}>{l}</SelectItem>)}</SelectContent>
    </Select>
  );
}

export default function TvSlots() {
  const { can } = useAuth();
  const { items, save, action } = useTvCollection("slots");
  const { items: programs } = useTvCollection("programs");
  const { items: videos } = useTvCollection("videos");
  const [open, setOpen] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(empty);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const pName = (id) => programs.find((p) => p.id === id)?.name;
  const vName = (id) => videos.find((v) => v.id === id)?.title;
  const openNew = () => { setEditId(null); setForm(empty); setOpen(true); };
  const openEdit = (s) => { setEditId(s.id); setForm({ ...empty, ...s }); setOpen(true); };
  const onSave = async (submit) => { if (await save({ ...form, weekday: +form.weekday, duration_min: +form.duration_min }, editId, submit)) setOpen(false); };
  const sorted = [...items].sort((a, b) => (a.date || `0${a.weekday}`).localeCompare(b.date || `0${b.weekday}`) || a.start.localeCompare(b.start));

  return (
    <div data-testid="tv-slots-admin">
      <div className="flex justify-between items-center mb-4">
        <p className="text-sm text-gray-500">Grilla semanal (hora Argentina). Solo los bloques aprobados salen al aire.</p>
        {can("tv_prepare") && <button onClick={openNew} data-testid="tv-slot-new" className="flex items-center gap-2 bg-nx-orange text-white px-4 py-2 rounded-md text-sm font-semibold"><Plus size={16} />Nuevo bloque</button>}
      </div>
      <div className="bg-white rounded-lg border overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500"><tr><th className="px-4 py-3">Día / horario</th><th className="px-4 py-3">Bloque</th><th className="px-4 py-3">Tipo</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3" /></tr></thead>
          <tbody>
            {sorted.map((s) => (
              <tr key={s.id} className="border-t" data-testid={`tv-slot-row-${s.id}`}>
                <td className="px-4 py-3"><p className="font-semibold">{s.date ? s.date : WEEKDAYS[s.weekday]}</p><p className="text-xs font-mono text-gray-500">{s.start} · {s.duration_min} min</p></td>
                <td className="px-4 py-3"><p className="font-semibold text-nx-dark">{s.title || pName(s.program_id) || "Sin título"}</p><p className="text-xs text-gray-400">{s.kind === "vod" ? vName(s.video_id) : s.live_source_type === "playout" ? "OBS → Servidor 24/7" : s.live_url}{s.origin ? ` · Fuente: ${s.origin}` : ""}</p></td>
                <td className="px-4 py-3">{s.kind === "live" ? <span className="inline-flex items-center gap-1 text-red-600 font-semibold"><Radio size={13} />Directo</span> : <span className="inline-flex items-center gap-1 text-gray-600"><Film size={13} />Grabado</span>}</td>
                <td className="px-4 py-3"><StatusPill status={s.status} note={s.review_note} /></td>
                <td className="px-4 py-3"><TvItemActions item={s} onEdit={openEdit} onAction={action} prefix="tv-slot" /></td>
              </tr>
            ))}
            {!items.length && <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-400">La grilla está vacía. Mientras tanto se emite la continuidad.</td></tr>}
          </tbody>
        </table>
      </div>
      <TvFormDialog open={open} onOpenChange={setOpen} title={editId ? "Editar bloque" : "Nuevo bloque de grilla"} editing={!!editId} onSave={onSave} testid="tv-slot-dialog">
        <div><Label>Programa</Label><Pick value={form.program_id} onChange={(v) => set("program_id", v)} options={programs.map((p) => [p.id, p.name])} placeholder="Sin programa" testid="tv-slot-program" /></div>
        <div><Label>Título del bloque (opcional)</Label><Input className="mt-1.5" value={form.title} onChange={(e) => set("title", e.target.value)} data-testid="tv-slot-title" /></div>
        <div className="flex gap-2">
          {[["vod", "Grabado (video)"], ["live", "Directo / cobertura"]].map(([k, l]) => (
            <button key={k} type="button" onClick={() => set("kind", k)} data-testid={`tv-slot-kind-${k}`}
              className={`px-3 py-1.5 text-sm rounded-md border ${form.kind === k ? "bg-nx-dark text-white border-nx-dark" : "text-gray-600"}`}>{l}</button>
          ))}
        </div>
        <div className="grid grid-cols-3 gap-3">
          <div><Label>Día</Label><Pick value={form.weekday} onChange={(v) => set("weekday", v)} options={WEEKDAYS.map((w, i) => [i, w])} testid="tv-slot-weekday" /></div>
          <div><Label>Inicio</Label><Input type="time" className="mt-1.5" value={form.start} onChange={(e) => set("start", e.target.value)} data-testid="tv-slot-start" /></div>
          <div><Label>Duración (min)</Label><Input type="number" min={1} className="mt-1.5" value={form.duration_min} onChange={(e) => set("duration_min", e.target.value)} data-testid="tv-slot-duration" /></div>
        </div>
        <div><Label>Fecha única (opcional; si se indica, no se repite semanalmente)</Label><Input type="date" className="mt-1.5" value={form.date} onChange={(e) => set("date", e.target.value)} data-testid="tv-slot-date" /></div>
        {form.kind === "vod" ? (
          <div><Label>Video a emitir</Label><Pick value={form.video_id} onChange={(v) => set("video_id", v)} options={videos.map((v) => [v.id, `${v.title}${v.status !== "approved" ? " (sin aprobar)" : ""}`])} placeholder="Elegí un video" testid="tv-slot-video" /></div>
        ) : (<>
          <div className="grid grid-cols-3 gap-3">
            <div><Label>Señal</Label><Pick value={form.live_source_type} onChange={(v) => set("live_source_type", v || "youtube")} options={[["youtube", "YouTube Live"], ["hls", "HLS (.m3u8)"], ["playout", "OBS → Servidor 24/7"]]} testid="tv-slot-live-source" /></div>
            {form.live_source_type !== "playout" && <div className="col-span-2"><Label>URL de la señal</Label><Input className="mt-1.5" value={form.live_url} onChange={(e) => set("live_url", e.target.value)} placeholder="https://www.youtube.com/live/…" data-testid="tv-slot-live-url" /></div>}
          </div>
          <div><Label>Fuente original (si es retransmisión autorizada)</Label><Input className="mt-1.5" value={form.origin} onChange={(e) => set("origin", e.target.value)} data-testid="tv-slot-origin" /></div>
        </>)}
        <div><Label>Notas de producción</Label><Textarea className="mt-1.5" value={form.notes} onChange={(e) => set("notes", e.target.value)} data-testid="tv-slot-notes" /></div>
      </TvFormDialog>
    </div>
  );
}
