import React, { useState } from "react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { PRIVACY_LABELS } from "@/lib/youtube";

export default function YtJobEdit({ job, onClose }) {
  const [f, setF] = useState({ title: job.title, description: job.description, tags: job.tags.join(", "), privacy: job.privacy, is_short: job.is_short });
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const save = async () => {
    try {
      await api.put(`/admin/youtube/jobs/${job.id}`, { ...f, tags: f.tags.split(",").map((t) => t.trim()).filter(Boolean) });
      toast.success("Metadatos guardados"); onClose(true);
    } catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "No se pudo guardar"); }
  };
  return (
    <Dialog open onOpenChange={() => onClose(false)}>
      <DialogContent className="max-w-2xl" data-testid="yt-job-edit-dialog">
        <DialogHeader><DialogTitle>Metadatos para YouTube</DialogTitle></DialogHeader>
        <div className="space-y-3">
          <div><Label>Título ({f.title.length}/100)</Label><Input maxLength={100} value={f.title} onChange={(e) => set("title", e.target.value)} data-testid="yt-edit-title" className="mt-1" /></div>
          <div><Label>Descripción</Label><Textarea rows={8} value={f.description} onChange={(e) => set("description", e.target.value)} data-testid="yt-edit-description" className="mt-1" /></div>
          <div><Label>Etiquetas (separadas por coma)</Label><Input value={f.tags} onChange={(e) => set("tags", e.target.value)} data-testid="yt-edit-tags" className="mt-1" /></div>
          <div className="flex items-center gap-6">
            <div className="w-44"><Label>Visibilidad</Label>
              <Select value={f.privacy} onValueChange={(v) => set("privacy", v)} disabled={job.test}>
                <SelectTrigger className="mt-1" data-testid="yt-edit-privacy"><SelectValue /></SelectTrigger>
                <SelectContent>{Object.entries(PRIVACY_LABELS).map(([k, l]) => <SelectItem key={k} value={k}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <label className="flex items-center gap-2 text-sm mt-5"><Switch checked={f.is_short} onCheckedChange={(v) => set("is_short", v)} data-testid="yt-edit-short" />Publicar como Short</label>
          </div>
        </div>
        <DialogFooter>
          <button type="button" onClick={() => onClose(false)} className="px-4 py-2 text-sm">Cancelar</button>
          <button type="button" onClick={save} className="px-4 py-2 rounded-md bg-nx-dark text-white text-sm font-semibold" data-testid="yt-edit-save">Guardar</button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
