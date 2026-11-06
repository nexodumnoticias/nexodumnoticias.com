import React, { useCallback, useEffect, useState } from "react";
import { FlaskConical, UploadCloud } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { fmtDuration } from "@/lib/tv";

// Noticias publicadas con video propio autorizado
export default function YtEligible({ status, reload, tick }) {
  const [items, setItems] = useState([]);
  const load = useCallback(() => api.get("/admin/youtube/eligible").then((r) => setItems(r.data.items)).catch(() => {}), []);
  useEffect(() => { load(); }, [load, tick]);
  const connected = status.auth?.state === "connected";
  const act = async (path, msg) => {
    try { await api.post(path); toast.success(msg); } catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Error"); }
    load(); reload();
  };
  return (
    <section className="bg-white border rounded-lg p-6" data-testid="yt-eligible">
      <h2 className="font-bold">Noticias con video propio</h2>
      <p className="text-xs text-gray-500 mb-4">Solo noticias publicadas, con archivo de video y declaración de derechos. Los videos incrustados de terceros no se suben.</p>
      {items.length === 0 && <p className="text-sm text-gray-400" data-testid="yt-eligible-empty">Todavía no hay noticias publicadas con video propio.</p>}
      <ul className="divide-y">
        {items.map((a) => (
          <li key={a.id} className="py-3 flex flex-wrap items-center gap-3" data-testid={`yt-eligible-${a.id}`}>
            <div className="flex-1 min-w-[220px]">
              <p className="text-sm font-semibold">{a.title}</p>
              <p className="text-xs text-gray-500">{a.author} · {fmtDuration(a.video_file?.duration)} · {a.is_short ? "Short" : "Video"}</p>
            </div>
            {a.queued ? <span className="text-xs text-gray-500">En la cola</span> : (
              <div className="flex gap-2">
                {a.tested ? <span className="self-center text-xs text-gray-500" data-testid={`yt-tested-${a.id}`}>Prueba enviada</span> : (
                <button type="button" disabled={!connected} onClick={() => act(`/admin/youtube/test-upload/${a.id}`, "Prueba privada en cola")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border text-xs font-semibold disabled:opacity-40" data-testid={`yt-test-upload-${a.id}`}>
                  <FlaskConical size={13} />Prueba privada
                </button>)}
                <button type="button" disabled={!connected || !status.settings.test_ok} onClick={() => act(`/admin/youtube/publish/${a.id}`, "Publicación en cola")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-red-600 text-white text-xs font-semibold disabled:opacity-40" data-testid={`yt-publish-${a.id}`}>
                  <UploadCloud size={13} />Publicar en YouTube
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
