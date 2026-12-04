import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw, ImageOff, ExternalLink, Pencil } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import AdminLayout from "@/components/admin/AdminLayout";
import { CATEGORY_META } from "@/lib/constants";

export default function AdminMediaReview() {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/admin/media-review").then((r) => setD(r.data)).catch(() => toast.error("No se pudo cargar la revisión")), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    if (!d?.running) return undefined;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [d?.running, load]);
  const run = async () => { await api.post("/admin/media-review/run"); toast.success("Revisión iniciada"); load(); };
  const issues = d?.issues || [];
  const missing = issues.filter((i) => i.kind === "Sin imagen destacada");
  const broken = issues.filter((i) => i.kind !== "Sin imagen destacada");
  const Row = ({ i }) => (
    <div className="p-4 flex flex-col md:flex-row md:items-center gap-3" data-testid={`media-issue-${i.slug}`}>
      <div className="flex-1 min-w-0">
        <p className="font-semibold text-nx-dark truncate">{i.title}</p>
        <p className="text-xs text-gray-500">{CATEGORY_META[i.category]?.label || i.category} · <span className="font-semibold text-red-600">{i.kind}</span> · {i.detail}</p>
        {i.url && <p className="text-[11px] text-gray-400 truncate">{i.url}</p>}
      </div>
      <div className="flex gap-2 shrink-0">
        <a href={`/${i.category}/${i.slug}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs border px-3 py-1.5 rounded hover:bg-gray-50"><ExternalLink size={13} />Ver</a>
        <Link to={`/redaccion-nexodum/editar/${i.article_id}`} data-testid={`media-issue-edit-${i.slug}`} className="inline-flex items-center gap-1 text-xs bg-nx-dark text-white px-3 py-1.5 rounded hover:bg-nx-orange"><Pencil size={13} />Corregir</Link>
      </div>
    </div>
  );
  return (
    <AdminLayout title="Revisión de imágenes y videos">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <p className="text-sm text-gray-500" data-testid="media-review-summary">
          {d?.running ? `Revisando… ${d.done} de ${d.total} notas` : d?.finished_at ? `Última revisión: ${new Date(d.finished_at).toLocaleString("es-AR")} · ${d.checked} notas · ${issues.length} problemas` : "Todavía no se hizo ninguna revisión."}
        </p>
        <button onClick={run} disabled={d?.running} data-testid="media-review-run" className="inline-flex items-center gap-2 bg-nx-orange hover:bg-orange-600 disabled:opacity-50 text-white px-4 py-2 rounded-md text-sm font-semibold">
          <RefreshCw size={15} className={d?.running ? "animate-spin" : ""} />{d?.running ? "Revisando" : "Revisar ahora"}
        </button>
      </div>
      <p className="text-xs text-gray-500 mb-4">La revisión no modifica nada. Cada nota se corrige a mano desde el editor, con material propio o autorizado.</p>
      {[["Imágenes o videos que no cargan", broken, "media-broken-list"], ["Notas sin imagen destacada", missing, "media-missing-list"]].map(([t, list, id]) => (
        <div key={id} className="mb-6">
          <h2 className="font-bold text-nx-dark mb-2 flex items-center gap-2"><ImageOff size={16} />{t} ({list.length})</h2>
          <div className="bg-white border border-gray-200 rounded-lg divide-y" data-testid={id}>
            {list.length ? list.map((i, k) => <Row key={`${i.slug}-${k}`} i={i} />) : <p className="p-4 text-sm text-gray-500">Sin problemas.</p>}
          </div>
        </div>
      ))}
    </AdminLayout>
  );
}
