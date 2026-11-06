import React, { useEffect, useState } from "react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { Switch } from "@/components/ui/switch";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { PRIVACY_LABELS } from "@/lib/youtube";

function Row({ title, hint, children }) {
  return (
    <div className="flex items-center justify-between gap-4 py-3 border-b last:border-0">
      <div><p className="text-sm font-semibold">{title}</p>{hint && <p className="text-xs text-gray-500">{hint}</p>}</div>
      {children}
    </div>
  );
}

export default function YtSettings({ status, reload }) {
  const [f, setF] = useState(status.settings);
  useEffect(() => setF(status.settings), [status.settings]);
  const save = async (patch) => {
    const next = { ...f, ...patch };
    try { await api.put("/admin/youtube/settings", next); setF(next); toast.success("Configuración guardada"); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "No se pudo guardar"); }
    finally { reload(); }
  };
  return (
    <section className="bg-white border rounded-lg p-6" data-testid="yt-settings">
      <h2 className="font-bold mb-2">Configuración</h2>
      <Row title="Publicación automática" hint={f.test_ok ? "Al publicar una noticia con video propio autorizado, se sube sola a YouTube" : "Sin validación en este entorno: el primer video se sube en privado y, al verificarse, los siguientes usan la visibilidad predeterminada"}>
        <Switch checked={!!f.auto_publish} disabled={status.auth?.state !== "connected" && !f.auto_publish} onCheckedChange={(v) => save({ auto_publish: v })} data-testid="yt-auto-publish-switch" />
      </Row>
      <Row title="Visibilidad predeterminada" hint="Las pruebas siempre se suben en privado">
        <Select value={f.default_privacy} onValueChange={(v) => save({ default_privacy: v })}>
          <SelectTrigger className="w-40" data-testid="yt-default-privacy"><SelectValue /></SelectTrigger>
          <SelectContent>{Object.entries(PRIVACY_LABELS).map(([k, l]) => <SelectItem key={k} value={k}>{l}</SelectItem>)}</SelectContent>
        </Select>
      </Row>
      <Row title="Shorts automáticos" hint="Videos verticales de hasta 3 minutos se publican como Shorts">
        <Switch checked={!!f.shorts_auto} onCheckedChange={(v) => save({ shorts_auto: v })} data-testid="yt-shorts-switch" />
      </Row>
      <Row title="Agregar a la videoteca de NEXODUM TV" hint="Como pendiente de aprobación, sin entrar a la grilla">
        <Switch checked={!!f.add_to_tv} onCheckedChange={(v) => save({ add_to_tv: v })} data-testid="yt-add-tv-switch" />
      </Row>
      <p className="text-xs text-gray-500 mt-3" data-testid="yt-quota">
        Subidas en las últimas 24 h: {status.uploads_24h} de ~{status.daily_upload_limit} · Prueba privada: {f.test_ok ? "aprobada" : "pendiente"}
      </p>
    </section>
  );
}
