import React, { useCallback, useEffect, useState } from "react";
import { Server, KeyRound, Copy, RefreshCw, Download } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const MODES = { live: "EN DIRECTO", breaking: "ÚLTIMO MOMENTO", recorded: "PROGRAMACIÓN GRABADA", slate: "PLACA INSTITUCIONAL" };

function Stat({ label, value, ok, testid }) {
  return (
    <div className="bg-white border rounded-lg p-4" data-testid={testid}>
      <p className="text-[11px] uppercase tracking-wider text-gray-500">{label}</p>
      <p className={`mt-1 font-bold ${ok === undefined ? "text-nx-dark" : ok ? "text-green-600" : "text-red-600"}`}>{value}</p>
    </div>
  );
}

export default function TvPlayout() {
  const { can } = useAuth();
  const [st, setSt] = useState(null);
  const [token, setToken] = useState("");
  const load = useCallback(() => api.get("/admin/tv/playout/status").then((r) => setSt(r.data)).catch(() => {}), []);
  useEffect(() => { load(); const id = setInterval(load, 15000); return () => clearInterval(id); }, [load]);

  const newToken = async () => {
    if (st?.has_token && !window.confirm("El token actual dejará de funcionar y habrá que actualizar el servidor. ¿Continuar?")) return;
    try { const { data } = await api.post("/admin/tv/playout/token"); setToken(data.token); load(); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail)); }
  };
  const downloadKit = async () => {
    if (st?.has_token && !window.confirm("Se genera un token nuevo: una instalación anterior dejará de conectarse. ¿Continuar?")) return;
    try {
      const { data } = await api.post("/admin/tv/playout/kit", null, { responseType: "blob" });
      const url = URL.createObjectURL(data);
      const a = document.createElement("a");
      a.href = url; a.download = "NEXODUM-TV-emision.zip"; a.click();
      URL.revokeObjectURL(url);
      toast.success("Kit descargado. Descomprimilo y ejecutá INICIAR-WINDOWS.bat");
      load();
    } catch (e) { toast.error("No se pudo generar el kit"); }
  };
  if (!st) return <p className="text-sm text-gray-400">Cargando…</p>;
  const hb = st.heartbeat || {};
  const ago = hb.at ? Math.round((Date.now() - new Date(hb.at).getTime()) / 1000) : null;

  return (
    <div className="space-y-6" data-testid="tv-playout">
      <div className="flex items-center gap-3">
        <Server size={20} className="text-nx-orange" />
        <p className="font-bold text-nx-dark">Servidor de emisión 24/7</p>
        <span data-testid="tv-playout-online" className={`text-[11px] font-black uppercase px-2 py-1 rounded ${st.online ? "bg-green-100 text-green-700" : "bg-gray-200 text-gray-600"}`}>
          {st.online ? "En línea" : st.enabled ? "Sin conexión" : "Desactivado"}
        </span>
        <button onClick={load} className="ml-auto text-gray-500 hover:text-nx-dark" data-testid="tv-playout-refresh" title="Actualizar"><RefreshCw size={16} /></button>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Stat label="Al aire en el servidor" value={MODES[hb.mode] || "—"} testid="tv-playout-mode" />
        <Stat label="Contenido" value={hb.title || "—"} testid="tv-playout-title" />
        <Stat label="Enlace a YouTube" value={!hb.uplink_configured ? "Sin clave" : hb.uplink_ok ? "Transmitiendo" : "Reconectando"} ok={hb.uplink_configured ? !!hb.uplink_ok : undefined} testid="tv-playout-uplink" />
        <Stat label="Entrada OBS" value={hb.live_input_ready ? "Recibiendo señal" : "Sin señal"} ok={hb.live_input_ready || undefined} testid="tv-playout-obs" />
        <Stat label="Último latido" value={ago === null ? "Nunca" : `hace ${ago} s`} ok={ago !== null && ago < 60} testid="tv-playout-heartbeat" />
        <Stat label="Reconexiones" value={hb.output_restarts ?? "—"} testid="tv-playout-restarts" />
        <Stat label="Videos en caché" value={hb.cache_files ?? "—"} testid="tv-playout-cache" />
        <Stat label="Conexión con el panel" value={hb.api_ok === false ? "Modo autónomo" : hb.api_ok ? "Sincronizado" : "—"} ok={hb.api_ok ?? undefined} testid="tv-playout-api" />
      </div>
      {hb.last_error && <p className="text-xs bg-amber-50 border border-amber-200 text-amber-800 rounded-md p-3" data-testid="tv-playout-error">Último aviso: {hb.last_error}</p>}

      {can("tv_admin") && (
        <div className="bg-white border rounded-lg p-5 space-y-3" data-testid="tv-playout-token-panel">
          <p className="flex items-center gap-2 font-bold text-nx-dark"><KeyRound size={16} />Token del servidor de emisión</p>
          <p className="text-sm text-gray-600">El servidor usa este token para leer la grilla y reportar su estado. Se muestra una sola vez. {st.has_token && `Generado: ${new Date(st.token_at).toLocaleString("es-AR")}.`}</p>
          {token && (
            <div className="flex gap-2 items-center" data-testid="tv-playout-token-value">
              <code className="flex-1 font-mono text-xs bg-gray-50 border rounded p-2 break-all">{token}</code>
              <button onClick={() => { navigator.clipboard.writeText(token); toast.success("Copiado"); }} className="p-2 border rounded" data-testid="tv-playout-token-copy"><Copy size={14} /></button>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <button onClick={downloadKit} className="px-4 py-2 text-sm rounded-md bg-nx-orange text-white font-semibold inline-flex items-center gap-2" data-testid="tv-playout-kit-download"><Download size={14} />Descargar kit para la computadora de emisión</button>
            <button onClick={newToken} className="px-4 py-2 text-sm rounded-md bg-nx-dark text-white font-semibold" data-testid="tv-playout-token-generate">{st.has_token ? "Regenerar token" : "Generar token"}</button>
          </div>
          <p className="text-xs text-gray-500">El kit ya incluye la dirección del panel y un token nuevo. Al ejecutarlo solo pide la clave de transmisión de YouTube, que queda guardada únicamente en esa computadora.</p>
          <p className="text-xs text-gray-500">Activá la señal 24/7 y cargá el ID del canal de YouTube en «Configuración técnica».</p>
        </div>
      )}

      <div className="bg-white border rounded-lg overflow-hidden">
        <p className="px-4 py-3 border-b text-xs font-bold uppercase text-gray-500">Registro de emisión</p>
        <table className="w-full text-sm" data-testid="tv-playout-log">
          <tbody>
            {(st.log || []).map((l) => (
              <tr key={l.at} className="border-t"><td className="px-4 py-2 text-gray-500 whitespace-nowrap">{new Date(l.at).toLocaleString("es-AR")}</td>
                <td className="px-4 py-2 font-semibold">{MODES[l.mode] || l.mode}</td><td className="px-4 py-2">{l.title}</td><td className="px-4 py-2 text-xs text-amber-700">{l.last_error}</td></tr>
            ))}
            {!st.log?.length && <tr><td className="px-4 py-8 text-center text-gray-400">El servidor todavía no se conectó.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
