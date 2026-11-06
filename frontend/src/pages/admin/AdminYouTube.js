import React, { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import api from "@/lib/api";
import AdminLayout from "@/components/admin/AdminLayout";
import YtConnection from "@/components/admin/youtube/YtConnection";
import YtSettings from "@/components/admin/youtube/YtSettings";
import YtEligible from "@/components/admin/youtube/YtEligible";
import YtJobs from "@/components/admin/youtube/YtJobs";
import { YT_STATES } from "@/lib/youtube";

export default function AdminYouTube() {
  const [status, setStatus] = useState(null);
  const [denied, setDenied] = useState(false);
  const [tick, setTick] = useState(0);
  const [params, setParams] = useSearchParams();
  const shown = useRef("");
  const reload = useCallback(() => {
    api.get("/admin/youtube/status").then((r) => setStatus(r.data)).catch((e) => {
      if (e.response?.status === 403) setDenied(true); else toast.error("No se pudo cargar YouTube");
    });
    setTick((t) => t + 1);
  }, []);

  useEffect(() => {
    if (denied) return undefined;
    reload(); const t = setInterval(reload, 20000); return () => clearInterval(t);
  }, [reload, denied]);
  useEffect(() => {
    const r = params.get("yt");
    if (!r) return;
    const msg = params.get("msg") || "";
    if (shown.current !== r + msg) {
      shown.current = r + msg;
      if (r === "ok") toast.success(msg); else toast.error(msg);
    }
    setParams({}, { replace: true });
  }, [params, setParams]);

  if (denied) {
    return <AdminLayout title="YouTube — Publicación automática"><p className="text-gray-500" data-testid="yt-no-permission">Solo el Administrador puede gestionar la publicación en YouTube.</p></AdminLayout>;
  }

  return (
    <AdminLayout title="YouTube — Publicación automática">
      {!status ? <p className="text-gray-400">Cargando…</p> : (
        <div className="space-y-6 max-w-5xl" data-testid="admin-youtube-page">
          <div className="flex flex-wrap gap-2" data-testid="yt-counts">
            {Object.entries(YT_STATES).map(([k, v]) => (
              <span key={k} className={`px-3 py-1 rounded-full text-xs font-bold ${v.cls}`} data-testid={`yt-count-${k}`}>{v.label}: {status.counts[k]}</span>
            ))}
          </div>
          <YtConnection status={status} reload={reload} />
          <YtSettings status={status} reload={reload} />
          <YtEligible status={status} reload={reload} tick={tick} />
          <YtJobs reload={reload} tick={tick} />
        </div>
      )}
    </AdminLayout>
  );
}
