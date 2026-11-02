import React, { useCallback, useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { WEEKDAYS } from "@/lib/tv";

const KINDS = { programs: "Programas", videos: "Videos", slots: "Bloques de grilla" };
const label = (k, i) => (k === "slots" ? `${i.title || "Bloque"} · ${i.date || WEEKDAYS[i.weekday]} ${i.start}` : i.title || i.name);

export default function TvApprovals() {
  const { can } = useAuth();
  const [data, setData] = useState({});
  const load = useCallback(() => api.get("/admin/tv/pending").then((r) => setData(r.data)).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  const act = async (k, id, a) => {
    const body = a === "reject" ? { note: window.prompt("Motivo del rechazo (opcional):") || "" } : {};
    try { await api.post(`/admin/tv/${k}/${id}/${a}`, body); toast.success(a === "approve" ? "Aprobado" : "Rechazado"); load(); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail)); }
  };
  const total = Object.values(data).reduce((n, l) => n + (l?.length || 0), 0);
  return (
    <div className="space-y-6" data-testid="tv-approvals">
      <p className="text-sm text-gray-500">{total ? `${total} elemento(s) esperan aprobación.` : "No hay propuestas pendientes."} {!can("tv_admin") && "Solo el Administrador puede aprobar."}</p>
      {Object.entries(KINDS).map(([k, l]) => (data[k]?.length ? (
        <div key={k} className="bg-white border rounded-lg">
          <p className="px-4 py-3 border-b text-xs font-bold uppercase text-gray-500">{l}</p>
          {data[k].map((i) => (
            <div key={i.id} className="px-4 py-3 border-b last:border-0 flex items-center gap-4" data-testid={`tv-pending-${i.id}`}>
              <div className="flex-1"><p className="font-semibold text-nx-dark">{label(k, i)}</p><p className="text-xs text-gray-400">Propuesto por {i.created_by_name} · {new Date(i.updated_at).toLocaleString("es-AR")}</p></div>
              {can("tv_admin") && (<>
                <button onClick={() => act(k, i.id, "approve")} data-testid={`tv-pending-approve-${i.id}`} className="flex items-center gap-1 text-sm px-3 py-1.5 rounded-md bg-green-600 text-white"><Check size={14} />Aprobar</button>
                <button onClick={() => act(k, i.id, "reject")} data-testid={`tv-pending-reject-${i.id}`} className="flex items-center gap-1 text-sm px-3 py-1.5 rounded-md border text-red-600"><X size={14} />Rechazar</button>
              </>)}
            </div>
          ))}
        </div>
      ) : null))}
    </div>
  );
}
