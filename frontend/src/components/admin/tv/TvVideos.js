import React, { useState } from "react";
import { Plus, Repeat } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { useAuth } from "@/context/AuthContext";
import { GENRES, fmtDuration, youtubeThumb, mediaSrc } from "@/lib/tv";
import useTvCollection from "@/components/admin/tv/useTvCollection";
import TvItemActions, { StatusPill } from "@/components/admin/tv/TvItemActions";
import TvFormDialog from "@/components/admin/tv/TvFormDialog";
import VideoUploader from "@/components/admin/tv/VideoUploader";
import ImageUploader from "@/components/admin/ImageUploader";
import { GenreSelect } from "@/components/admin/tv/TvPrograms";

const empty = { title: "", description: "", program_id: "", genre: "noticiero", source_type: "youtube", url: "", duration_sec: 0,
  thumbnail: "", origin: "", origin_authorized: false, in_library: true, in_continuity: false, continuity_order: 0, language: "es", subtitles_url: "", assigned_to: [] };

function DurationInput({ value, onChange }) {
  const m = Math.floor(value / 60), s = value % 60;
  return (
    <div className="flex items-center gap-2 mt-1.5">
      <Input type="number" min={0} value={m} onChange={(e) => onChange(Math.max(0, +e.target.value) * 60 + s)} className="w-24" data-testid="tv-video-duration-min" /><span className="text-sm text-gray-500">min</span>
      <Input type="number" min={0} max={59} value={s} onChange={(e) => onChange(m * 60 + Math.min(59, Math.max(0, +e.target.value)))} className="w-20" data-testid="tv-video-duration-sec" /><span className="text-sm text-gray-500">seg</span>
    </div>
  );
}

function Toggle({ label, hint, checked, onChange, testid }) {
  return (
    <label className="flex items-start justify-between gap-4 border rounded-md p-3">
      <span><span className="text-sm font-medium">{label}</span>{hint && <span className="block text-xs text-gray-500">{hint}</span>}</span>
      <Switch checked={checked} onCheckedChange={onChange} data-testid={testid} />
    </label>
  );
}

export default function TvVideos() {
  const { can } = useAuth();
  const { items, save, action } = useTvCollection("videos");
  const { items: programs } = useTvCollection("programs");
  const [open, setOpen] = useState(false);
  const [editId, setEditId] = useState(null);
  const [form, setForm] = useState(empty);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const openNew = () => { setEditId(null); setForm(empty); setOpen(true); };
  const openEdit = (v) => { setEditId(v.id); setForm({ ...empty, ...v }); setOpen(true); };
  const onSave = async (submit) => { if (await save(form, editId, submit)) setOpen(false); };

  return (
    <div data-testid="tv-videos-admin">
      <div className="flex justify-between items-center mb-4">
        <p className="text-sm text-gray-500">Videoteca y lista de continuidad automática (se emite cuando no hay directo ni grilla).</p>
        {can("tv_prepare") && <button onClick={openNew} data-testid="tv-video-new" className="flex items-center gap-2 bg-nx-orange text-white px-4 py-2 rounded-md text-sm font-semibold"><Plus size={16} />Nuevo video</button>}
      </div>
      <div className="bg-white rounded-lg border overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500"><tr><th className="px-4 py-3">Video</th><th className="px-4 py-3">Fuente</th><th className="px-4 py-3">Duración</th><th className="px-4 py-3">Uso</th><th className="px-4 py-3">Estado</th><th className="px-4 py-3" /></tr></thead>
          <tbody>
            {items.map((v) => (
              <tr key={v.id} className="border-t" data-testid={`tv-video-row-${v.id}`}>
                <td className="px-4 py-3"><div className="flex items-center gap-3">
                  <div className="w-24 aspect-video bg-gray-100 rounded overflow-hidden shrink-0">{(v.thumbnail || youtubeThumb(v.url)) && <img src={mediaSrc(v.thumbnail) || youtubeThumb(v.url)} alt="" className="w-full h-full object-cover" />}</div>
                  <div><p className="font-semibold text-nx-dark">{v.title}</p><p className="text-xs text-gray-400">{GENRES[v.genre]}{v.origin ? ` · Fuente: ${v.origin}` : ""}</p></div>
                </div></td>
                <td className="px-4 py-3">{v.source_type === "file" ? "Archivo" : "YouTube"}</td>
                <td className="px-4 py-3 font-mono">{fmtDuration(v.duration_sec)}</td>
                <td className="px-4 py-3 text-xs">
                  {v.in_continuity && <span className="inline-flex items-center gap-1 text-nx-blue font-semibold"><Repeat size={12} />Continuidad #{v.continuity_order}</span>}
                  {v.in_library && <p className="text-gray-500">Videoteca</p>}
                </td>
                <td className="px-4 py-3"><StatusPill status={v.status} note={v.review_note} /></td>
                <td className="px-4 py-3"><TvItemActions item={v} onEdit={openEdit} onAction={action} prefix="tv-video" /></td>
              </tr>
            ))}
            {!items.length && <tr><td colSpan={6} className="px-4 py-10 text-center text-gray-400">Todavía no hay videos cargados.</td></tr>}
          </tbody>
        </table>
      </div>
      <TvFormDialog open={open} onOpenChange={setOpen} title={editId ? "Editar video" : "Nuevo video"} editing={!!editId} onSave={onSave} testid="tv-video-dialog" wide>
        <div><Label>Título</Label><Input className="mt-1.5" value={form.title} onChange={(e) => set("title", e.target.value)} data-testid="tv-video-title" /></div>
        <div><Label>Descripción</Label><Textarea className="mt-1.5" value={form.description} onChange={(e) => set("description", e.target.value)} data-testid="tv-video-description" /></div>
        <div className="grid grid-cols-2 gap-4">
          <div><Label>Género</Label><GenreSelect value={form.genre} onChange={(v) => set("genre", v)} testid="tv-video-genre" /></div>
          <div><Label>Programa</Label>
            <Select value={form.program_id || "none"} onValueChange={(v) => set("program_id", v === "none" ? "" : v)}>
              <SelectTrigger className="mt-1.5" data-testid="tv-video-program"><SelectValue /></SelectTrigger>
              <SelectContent><SelectItem value="none">Sin programa</SelectItem>{programs.map((p) => <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
        </div>
        <div><Label>Origen del video</Label>
          <div className="flex gap-2 mt-1.5">
            {[["youtube", "URL de YouTube"], ["file", "Archivo propio"]].map(([k, l]) => (
              <button key={k} type="button" onClick={() => set("source_type", k)} data-testid={`tv-video-source-${k}`}
                className={`px-3 py-1.5 text-sm rounded-md border ${form.source_type === k ? "bg-nx-dark text-white border-nx-dark" : "text-gray-600"}`}>{l}</button>
            ))}
          </div>
        </div>
        {form.source_type === "youtube" ? (
          <div><Label>URL de YouTube</Label><Input className="mt-1.5" placeholder="https://www.youtube.com/watch?v=…" value={form.url} onChange={(e) => set("url", e.target.value)} data-testid="tv-video-url" /></div>
        ) : form.url ? (
          <div className="text-sm bg-gray-50 border rounded-md p-3 flex justify-between items-center"><span className="truncate" data-testid="tv-video-file-url">{form.url}</span><button type="button" className="text-red-500 text-xs" onClick={() => set("url", "")}>Quitar</button></div>
        ) : <VideoUploader onUploaded={({ url, duration }) => setForm((f) => ({ ...f, url, duration_sec: duration || f.duration_sec }))} />}
        <div><Label>Duración (necesaria para la programación sincronizada)</Label><DurationInput value={form.duration_sec} onChange={(v) => set("duration_sec", v)} /></div>
        <ImageUploader value={form.thumbnail} onChange={(v) => set("thumbnail", v)} label="Miniatura (opcional)" testid="tv-video-thumb" compact />
        <div className="grid grid-cols-2 gap-4">
          <Toggle label="Mostrar en Videoteca" checked={form.in_library} onChange={(v) => set("in_library", v)} testid="tv-video-in-library" />
          <Toggle label="Incluir en continuidad 24/7" checked={form.in_continuity} onChange={(v) => set("in_continuity", v)} testid="tv-video-in-continuity" />
        </div>
        {form.in_continuity && <div><Label>Orden en la continuidad</Label><Input type="number" className="mt-1.5 w-28" value={form.continuity_order} onChange={(e) => set("continuity_order", +e.target.value)} data-testid="tv-video-order" /></div>}
        <div><Label>Fuente original (solo retransmisiones de terceros)</Label><Input className="mt-1.5" placeholder="Ej.: Casa Rosada — transmisión oficial" value={form.origin} onChange={(e) => set("origin", e.target.value)} data-testid="tv-video-origin" /></div>
        {form.origin && <Toggle label="Cuento con autorización para retransmitir" hint="Obligatorio para material de terceros." checked={form.origin_authorized} onChange={(v) => set("origin_authorized", v)} testid="tv-video-origin-authorized" />}
        <div><Label>Subtítulos .vtt (preparado para próximas versiones)</Label><Input className="mt-1.5" value={form.subtitles_url} onChange={(e) => set("subtitles_url", e.target.value)} data-testid="tv-video-subtitles" /></div>
      </TvFormDialog>
    </div>
  );
}
