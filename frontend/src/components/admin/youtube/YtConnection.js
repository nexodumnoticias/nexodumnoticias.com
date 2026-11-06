import React, { useState } from "react";
import { Youtube, Link2, Unlink, PlugZap, Copy, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { fmtDate } from "@/lib/youtube";

function Btn({ onClick, busy, icon: Icon, children, testid, tone = "dark", disabled }) {
  const tones = { dark: "bg-nx-dark text-white", red: "bg-red-600 text-white", ghost: "border border-gray-300 text-gray-700" };
  return (
    <button type="button" onClick={onClick} disabled={busy || disabled} data-testid={testid}
      className={`inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm font-semibold disabled:opacity-50 transition-opacity ${tones[tone]}`}>
      {busy ? <Loader2 size={15} className="animate-spin" /> : <Icon size={15} />}{children}
    </button>
  );
}

function SetupGuide({ status }) {
  const copy = (t) => navigator.clipboard.writeText(t).then(() => toast.success("Copiado"));
  return (
    <div className="mt-4 rounded-md bg-amber-50 border border-amber-200 p-4 text-sm text-amber-900 space-y-2" data-testid="yt-setup-guide">
      <p className="font-semibold">Falta cargar las credenciales de Google (ID de cliente y secreto).</p>
      <p>URI de redireccionamiento autorizado para registrar en Google Cloud:</p>
      {[status.redirect_uri, status.redirect_uri_production].filter((v, i, a) => a.indexOf(v) === i).map((u) => (
        <button key={u} type="button" onClick={() => copy(u)} className="flex items-center gap-2 font-mono text-xs bg-white border rounded px-2 py-1 w-full text-left" data-testid="yt-redirect-uri">
          <Copy size={12} />{u}
        </button>
      ))}
    </div>
  );
}

export default function YtConnection({ status, reload }) {
  const [busy, setBusy] = useState("");
  const auth = status.auth;
  const connected = auth?.state === "connected";
  const run = async (key, fn) => {
    setBusy(key);
    try { await fn(); } catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Error"); }
    finally { setBusy(""); reload(); }
  };
  const connect = () => run("connect", async () => { const { data } = await api.post("/admin/youtube/connect"); window.location.href = data.auth_url; });
  const disconnect = () => { if (window.confirm("¿Desconectar YouTube? Se desactiva la publicación automática.")) run("disconnect", () => api.post("/admin/youtube/disconnect").then(() => toast.success("YouTube desconectado"))); };
  const test = () => run("test", async () => { const { data } = await api.post("/admin/youtube/test-connection"); toast.success(`Conexión correcta: ${data.channel_title}`); });

  return (
    <section className="bg-white border rounded-lg p-6" data-testid="yt-connection">
      <div className="flex flex-wrap items-center gap-4">
        {auth?.thumbnail ? <img src={auth.thumbnail} alt="" className="w-12 h-12 rounded-full" /> : <div className="w-12 h-12 rounded-full bg-red-50 flex items-center justify-center"><Youtube className="text-red-600" /></div>}
        <div className="flex-1 min-w-[200px]">
          <p className="text-xs uppercase tracking-widest text-gray-400">Canal oficial</p>
          <p className="font-bold text-lg" data-testid="yt-channel-title">{connected ? auth.channel_title : auth?.state === "expired" ? "Autorización vencida: reconectá" : "Sin conectar"}</p>
          {connected && <p className="text-xs text-gray-500" data-testid="yt-channel-id">{auth.channel_handle} · {auth.channel_id} · conectado por {auth.connected_by} el {fmtDate(auth.connected_at)}</p>}
          {auth?.last_error && <p className="text-xs text-red-600 mt-1" data-testid="yt-connection-error">{auth.last_error}</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          {!connected && <Btn onClick={connect} busy={busy === "connect"} icon={Link2} tone="red" disabled={!status.configured} testid="yt-connect-btn">Conectar YouTube</Btn>}
          {connected && <Btn onClick={test} busy={busy === "test"} icon={PlugZap} testid="yt-test-connection-btn">Probar conexión</Btn>}
          {auth && <Btn onClick={disconnect} busy={busy === "disconnect"} icon={Unlink} tone="ghost" testid="yt-disconnect-btn">Desconectar</Btn>}
        </div>
      </div>
      {!status.configured && <SetupGuide status={status} />}
    </section>
  );
}
