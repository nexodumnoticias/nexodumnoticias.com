import React, { useState } from "react";
import { Radio, Siren, Square, ExternalLink } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import TvPlayer from "@/components/tv/TvPlayer";
import StateBadge from "@/components/tv/StateBadge";
import { useTvNow, fmtTime } from "@/lib/tv";

const emptySig = { source_type: "youtube", url: "", title: "", message: "", origin: "" };

function SignalForm({ kind, active, onDone }) {
  const [f, setF] = useState(emptySig);
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const breaking = kind === "breaking";
  const call = async (act) => {
    if (act === "start" && !window.confirm(breaking ? "¿Interrumpir la programación con ÚLTIMO MOMENTO?" : "¿Autorizar la salida al aire en directo?")) return;
    try { await api.post(`/admin/tv/${kind}/${act}`, act === "start" ? f : {}); toast.success(act === "start" ? "Al aire" : "Señal finalizada"); onDone(); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail)); }
  };
  return (
    <div className={`bg-white border rounded-lg p-5 ${breaking ? "border-red-200" : ""}`} data-testid={`tv-${kind}-panel`}>
      <p className="flex items-center gap-2 font-bold text-nx-dark">{breaking ? <Siren size={18} className="text-red-600" /> : <Radio size={18} className="text-red-600" />}
        {breaking ? "Interrupción por último momento" : "Salida al aire en directo"}
        {active && <span className="ml-auto text-[10px] font-black uppercase bg-red-600 text-white px-2 py-1 rounded">Activo</span>}</p>
      {active ? (
        <button onClick={() => call("stop")} data-testid={`tv-${kind}-stop`} className="mt-4 w-full flex items-center justify-center gap-2 bg-nx-dark text-white py-2.5 rounded-md text-sm font-semibold"><Square size={14} />Finalizar y retomar la programación</button>
      ) : (
        <div className="mt-4 space-y-3">
          <div className="flex gap-2">
            {[["playout", "OBS → Servidor 24/7"], ["youtube", "YouTube Live"], ["hls", "HLS (.m3u8)"]].map(([k, l]) => (
              <button key={k} type="button" onClick={() => set("source_type", k)} data-testid={`tv-${kind}-source-${k}`}
                className={`px-3 py-1.5 text-xs rounded-md border ${f.source_type === k ? "bg-nx-dark text-white" : "text-gray-600"}`}>{l}</button>
            ))}
          </div>
          {f.source_type !== "playout" ? <div><Label>URL de la señal</Label><Input className="mt-1" value={f.url} onChange={(e) => set("url", e.target.value)} placeholder={f.source_type === "hls" ? "https://…/stream.m3u8" : "https://www.youtube.com/live/…"} data-testid={`tv-${kind}-url`} /></div>
            : <p className="text-xs text-gray-500" data-testid={`tv-${kind}-playout-hint`}>El servidor 24/7 toma la señal de OBS (rtmp://SERVIDOR:1935/live/studio) y la emite en el canal continuo. Si OBS se corta, vuelve sola la programación.</p>}
          <div><Label>Título en pantalla</Label><Input className="mt-1" value={f.title} onChange={(e) => set("title", e.target.value)} data-testid={`tv-${kind}-title`} /></div>
          {breaking && <div><Label>Mensaje</Label><Textarea className="mt-1" value={f.message} onChange={(e) => set("message", e.target.value)} data-testid="tv-breaking-message-input" /></div>}
          <div><Label>Fuente original (retransmisión autorizada)</Label><Input className="mt-1" value={f.origin} onChange={(e) => set("origin", e.target.value)} data-testid={`tv-${kind}-origin`} /></div>
          <button onClick={() => call("start")} data-testid={`tv-${kind}-start`} className="w-full bg-red-600 hover:bg-red-700 text-white py-2.5 rounded-md text-sm font-bold uppercase tracking-wider transition-colors">
            {breaking ? "Interrumpir programación" : "Autorizar salida al aire"}
          </button>
        </div>
      )}
    </div>
  );
}

export default function TvControl() {
  const { can } = useAuth();
  const { data, reload } = useTvNow(15000);
  const [failed, setFailed] = useState(false);
  const title = data?.signal?.title || data?.video?.title;
  return (
    <div className="grid xl:grid-cols-12 gap-6" data-testid="tv-control">
      <div className="xl:col-span-7 space-y-4">
        <div className="bg-nx-dark rounded-lg overflow-hidden">
          <TvPlayer data={data} onFailChange={setFailed} />
          <div className="p-4 flex items-center gap-3 flex-wrap">
            {data && <StateBadge state={failed ? "off_air" : data.state} label={failed ? "FUERA DEL AIRE" : data.label} />}
            <p className="text-white text-sm font-semibold" data-testid="tv-control-now-title">{title || "Sin señal"}</p>
            {failed && <p className="w-full text-xs text-amber-300" data-testid="tv-control-playback-error">Este navegador no pudo reproducir «{title}». Verificá que el video sea público y permita inserción; el público ve la placa «Fuera del aire».</p>}
            <a href="/en-vivo" target="_blank" rel="noreferrer" className="ml-auto text-xs text-slate-300 hover:text-white flex items-center gap-1" data-testid="tv-control-open-public"><ExternalLink size={13} />Ver /en-vivo</a>
          </div>
        </div>
        {data?.next && <p className="text-sm text-gray-600" data-testid="tv-control-next">A continuación: <b>{data.next.title}</b> · {fmtTime(data.next.starts_at)} h</p>}
        <p className="text-xs text-gray-500">Prioridad de emisión: Último momento → Directo → Grilla aprobada → Continuidad automática → Placa «Fuera del aire».</p>
      </div>
      <div className="xl:col-span-5 space-y-4">
        {can("tv_admin") ? (<>
          <SignalForm kind="live" active={!!data?.live_active} onDone={reload} />
          <SignalForm kind="breaking" active={data?.state === "breaking"} onDone={reload} />
        </>) : (
          <div className="bg-white border rounded-lg p-5 text-sm text-gray-600" data-testid="tv-control-no-admin">
            Solo el Administrador puede autorizar la salida al aire e interrumpir la programación. Podés preparar programas, videos y bloques de grilla para su aprobación.
          </div>
        )}
      </div>
    </div>
  );
}
