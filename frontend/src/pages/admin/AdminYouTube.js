import React, { useCallback, useEffect, useState } from "react";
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
  const [tick, setTick] = useState(0);
  const [params, setParams] = useSearchParams();
  const reload = useCallback(() => {
    api.get("/admin/youtube/status").then((r) => setStatus(r.data)).catch(() => toast.error("No se pudo cargar YouTube"));
    setTick((t) => t + 1);
  }, []);

  useEffect(() => { reload(); const t = setInterval(reload, 20000); return () => clearInterval(t); }, [reload]);
  useEffect(() => {
    const r = params.get("yt");
    if (!r) return;
    const msg = params.get("msg") || "";
    if (r === "ok") toast.success(msg); else toast.error(msg);
    setParams({}, { replace: true });
  }, [params, setParams]);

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
