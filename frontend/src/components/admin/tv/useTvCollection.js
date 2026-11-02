import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";

const err = (e) => toast.error(formatApiErrorDetail(e.response?.data?.detail));

// CRUD + flujo de aprobación para programas, videos y bloques de grilla
export default function useTvCollection(kind) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try { const { data } = await api.get(`/admin/tv/${kind}`); setItems(data.items); }
    catch (e) { err(e); } finally { setLoading(false); }
  }, [kind]);
  useEffect(() => { load(); }, [load]);

  const save = async (form, id, submit = false) => {
    try {
      if (id) await api.put(`/admin/tv/${kind}/${id}`, form);
      else await api.post(`/admin/tv/${kind}${submit ? "?submit=1" : ""}`, form);
      toast.success("Guardado");
      await load();
      return true;
    } catch (e) { err(e); return false; }
  };
  const action = async (id, act, body) => {
    try {
      if (act === "delete") await api.delete(`/admin/tv/${kind}/${id}`);
      else await api.post(`/admin/tv/${kind}/${id}/${act}`, body || {});
      toast.success({ delete: "Eliminado", submit: "Enviado a aprobación", approve: "Aprobado", reject: "Rechazado" }[act]);
      await load();
    } catch (e) { err(e); }
  };
  return { items, loading, load, save, action };
}
