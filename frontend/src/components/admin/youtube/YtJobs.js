import React, { useCallback, useEffect, useState } from "react";
import { RotateCcw, Pencil, X, ExternalLink, ChevronDown } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { YT_STATES, PRIVACY_LABELS, fmtDate } from "@/lib/youtube";
import YtJobEdit from "@/components/admin/youtube/YtJobEdit";

function JobRow({ j, onAction, onEdit }) {
  const [open, setOpen] = useState(false);
  const st = YT_STATES[j.status] || YT_STATES.pending;
  const editable = !j.youtube_id && ["pending", "error", "review"].includes(j.status);
  return (
    <li className="py-3" data-testid={`yt-job-${j.id}`}>
      <div className="flex flex-wrap items-center gap-3">
        <span className={`px-2 py-0.5 rounded text-xs font-bold ${st.cls}`} data-testid={`yt-job-status-${j.id}`}>{st.label}</span>
        <div className="flex-1 min-w-[220px]">
          <p className="text-sm font-semibold">{j.title}{j.test && <span className="ml-2 text-[10px] uppercase bg-gray-800 text-white px-1.5 py-0.5 rounded">Prueba</span>}</p>
          <p className="text-xs text-gray-500">{j.is_short ? "Short" : "Video"} · {PRIVACY_LABELS[j.privacy]} · {fmtDate(j.created_at)}{j.verified ? " · verificado en YouTube" : j.youtube_id ? " · verificando…" : ""}</p>
          {(j.last_error || j.review_note) && <p className="text-xs text-red-600 mt-0.5" data-testid={`yt-job-error-${j.id}`}>{j.review_note || j.last_error}</p>}
        </div>
        <div className="flex items-center gap-2">
          {j.youtube_url && <a href={j.youtube_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-nx-blue font-semibold" data-testid={`yt-job-link-${j.id}`}><ExternalLink size={13} />YouTube</a>}
          {editable && <button type="button" onClick={() => onEdit(j)} className="p-1.5 rounded hover:bg-gray-100" title="Editar" data-testid={`yt-job-edit-${j.id}`}><Pencil size={14} /></button>}
          {["error", "review"].includes(j.status) && <button type="button" onClick={() => onAction("retry", j)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded border text-xs font-semibold" data-testid={`yt-job-retry-${j.id}`}><RotateCcw size={13} />Reintentar publicación</button>}
          {editable && <button type="button" onClick={() => onAction("cancel", j)} className="p-1.5 rounded hover:bg-red-50 text-red-600" title="Cancelar" data-testid={`yt-job-cancel-${j.id}`}><X size={14} /></button>}
          <button type="button" onClick={() => setOpen(!open)} className="p-1.5 rounded hover:bg-gray-100" data-testid={`yt-job-log-toggle-${j.id}`}><ChevronDown size={14} className={open ? "rotate-180" : ""} /></button>
        </div>
      </div>
      {open && (
        <ul className="mt-2 ml-2 border-l pl-3 space-y-1 text-xs text-gray-600" data-testid={`yt-job-log-${j.id}`}>
          {[...(j.log || [])].reverse().map((l, i) => <li key={i} className={l.level === "error" ? "text-red-600" : ""}>{fmtDate(l.at)} — {l.msg}</li>)}
        </ul>
      )}
    </li>
  );
}

export default function YtJobs({ reload, tick }) {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("");
  const [editing, setEditing] = useState(null);
  const load = useCallback(() => api.get("/admin/youtube/jobs", { params: filter ? { status: filter } : {} }).then((r) => setItems(r.data.items)).catch(() => {}), [filter]);
  useEffect(() => { load(); }, [load, tick]);
  const onAction = async (kind, j) => {
    if (kind === "cancel" && !window.confirm("¿Cancelar esta publicación?")) return;
    try {
      if (kind === "retry") await api.post(`/admin/youtube/jobs/${j.id}/retry`);
      else await api.delete(`/admin/youtube/jobs/${j.id}`);
      toast.success(kind === "retry" ? "Reintento en cola" : "Publicación cancelada");
    } catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Error"); }
    load(); reload();
  };
  return (
    <section className="bg-white border rounded-lg p-6" data-testid="yt-jobs">
      <div className="flex flex-wrap items-center gap-2 mb-3">
        <h2 className="font-bold mr-auto">Cola y registro de publicaciones</h2>
        {[["", "Todas"], ...Object.entries(YT_STATES).map(([k, v]) => [k, v.label])].map(([k, l]) => (
          <button key={k || "all"} type="button" onClick={() => setFilter(k)} data-testid={`yt-jobs-filter-${k || "all"}`}
            className={`px-2.5 py-1 rounded-full text-xs font-semibold ${filter === k ? "bg-nx-dark text-white" : "bg-gray-100 text-gray-600"}`}>{l}</button>
        ))}
      </div>
      {items.length === 0 && <p className="text-sm text-gray-400" data-testid="yt-jobs-empty">Sin publicaciones.</p>}
      <ul className="divide-y">{items.map((j) => <JobRow key={j.id} j={j} onAction={onAction} onEdit={setEditing} />)}</ul>
      {editing && <YtJobEdit job={editing} onClose={(changed) => { setEditing(null); if (changed) load(); }} />}
    </section>
  );
}
