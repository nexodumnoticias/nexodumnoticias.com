import React, { useEffect, useState } from "react";
import { Eye, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function TvSettings() {
  const [f, setF] = useState(null);
  const [revealed, setRevealed] = useState("");
  useEffect(() => { api.get("/admin/tv/settings").then((r) => setF(r.data)).catch((e) => toast.error(formatApiErrorDetail(e.response?.data?.detail))); }, []);
  if (!f) return <p className="text-sm text-gray-400">Cargando…</p>;
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const save = async () => {
    try { const { data } = await api.put("/admin/tv/settings", f); setF(data); setRevealed(""); toast.success("Configuración guardada"); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail)); }
  };
  const reveal = async () => { const { data } = await api.post("/admin/tv/settings/reveal-key"); setRevealed(data.stream_key || "(vacía)"); };
  return (
    <div className="max-w-2xl bg-white border rounded-lg p-6 space-y-5" data-testid="tv-settings">
      <p className="flex gap-2 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-md p-3"><ShieldAlert size={16} className="shrink-0 mt-0.5" />Datos técnicos confidenciales. Solo visibles para el Administrador; cada consulta de la clave queda registrada.</p>
      <div><Label>Servidor RTMP (OBS → YouTube Live)</Label><Input className="mt-1.5" value={f.rtmp_server} onChange={(e) => set("rtmp_server", e.target.value)} data-testid="tv-settings-rtmp" /></div>
      <div><Label>Clave de transmisión</Label>
        <div className="flex gap-2 mt-1.5">
          <Input type="password" value={f.stream_key || ""} onChange={(e) => set("stream_key", e.target.value)} placeholder="Pegá la clave de YouTube Studio" data-testid="tv-settings-stream-key" />
          {f.has_stream_key && <button type="button" onClick={reveal} className="px-3 border rounded-md text-gray-600" data-testid="tv-settings-reveal" title="Mostrar"><Eye size={16} /></button>}
        </div>
        {revealed && <p className="mt-1 font-mono text-xs bg-gray-50 p-2 rounded break-all" data-testid="tv-settings-revealed">{revealed}</p>}
      </div>
      <div><Label>Canal de YouTube</Label><Input className="mt-1.5" value={f.youtube_channel_url} onChange={(e) => set("youtube_channel_url", e.target.value)} placeholder="https://www.youtube.com/@nexodum" data-testid="tv-settings-youtube" /></div>
      <div><Label>URL HLS por defecto (para un CDN/servidor propio en el futuro)</Label><Input className="mt-1.5" value={f.default_hls_url} onChange={(e) => set("default_hls_url", e.target.value)} placeholder="https://…/live.m3u8" data-testid="tv-settings-hls" /></div>
      <div><Label>Idiomas de emisión (separados por coma)</Label><Input className="mt-1.5" value={(f.languages || []).join(", ")} onChange={(e) => set("languages", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))} data-testid="tv-settings-languages" /></div>
      <button onClick={save} className="bg-nx-orange text-white px-5 py-2.5 rounded-md text-sm font-semibold" data-testid="tv-settings-save">Guardar configuración</button>
    </div>
  );
}
