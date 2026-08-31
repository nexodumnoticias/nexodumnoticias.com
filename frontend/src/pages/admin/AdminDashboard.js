import React, { useEffect, useState, useCallback } from "react";
import { Link } from "react-router-dom";
import { FileText, CheckCircle2, FilePen, Mail, Pencil, Trash2, Eye, EyeOff, Plus } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import AdminLayout from "@/components/admin/AdminLayout";
import { CATEGORY_META, formatDate } from "@/lib/constants";
import { toast } from "sonner";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";

function Stat({ icon: Icon, label, value, color }) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-5 flex items-center gap-4">
      <div className="w-11 h-11 rounded-md flex items-center justify-center" style={{ backgroundColor: `${color}18` }}>
        <Icon size={22} style={{ color }} />
      </div>
      <div><p className="text-2xl font-black text-nx-dark">{value}</p><p className="text-xs text-gray-500 uppercase tracking-wider">{label}</p></div>
    </div>
  );
}

export default function AdminDashboard() {
  const [articles, setArticles] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);
  const { can } = useAuth();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [a, s] = await Promise.all([api.get("/admin/articles"), api.get("/admin/stats")]);
      setArticles(a.data.items); setStats(s.data);
    } finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const togglePublish = async (art) => {
    try {
      if (art.status === "published") { await api.post(`/admin/articles/${art.id}/unpublish`); toast.success("Artículo despublicado"); }
      else { await api.post(`/admin/articles/${art.id}/publish`); toast.success("Artículo publicado"); }
      load();
    } catch (e) { toast.error(e.response?.data?.detail || "Acción no permitida"); }
  };

  const remove = async (id) => {
    try { await api.delete(`/admin/articles/${id}`); toast.success("Artículo eliminado"); load(); }
    catch (e) { toast.error(e.response?.data?.detail || "No se pudo eliminar"); }
  };

  return (
    <AdminLayout title="Panel de control">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <Stat icon={FileText} label="Artículos" value={stats.total ?? "–"} color="#0055FF" />
        <Stat icon={CheckCircle2} label="Publicados" value={stats.published ?? "–"} color="#16a34a" />
        <Stat icon={FilePen} label="Borradores" value={stats.drafts ?? "–"} color="#FF6B35" />
        <Stat icon={Mail} label="Mensajes" value={stats.contacts ?? "–"} color="#8A2BE2" />
      </div>

      <div className="flex items-center justify-between mb-4">
        <h2 className="font-serif font-black text-lg text-nx-dark">Artículos</h2>
        <Link to="/admin/nuevo" data-testid="admin-new-article-btn"
          className="inline-flex items-center gap-2 nx-gradient-bg text-white font-bold px-4 py-2 rounded-md text-xs uppercase tracking-wider">
          <Plus size={15} /> Nuevo
        </Link>
      </div>

      <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm" data-testid="admin-articles-table">
            <thead className="bg-gray-50 text-left text-xs uppercase tracking-wider text-gray-500">
              <tr>
                <th className="px-4 py-3">Título</th>
                <th className="px-4 py-3">Sección</th>
                <th className="px-4 py-3">Estado</th>
                <th className="px-4 py-3">Fecha</th>
                <th className="px-4 py-3 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {loading ? (
                <tr><td colSpan={5} className="px-4 py-10 text-center text-gray-400">Cargando…</td></tr>
              ) : articles.map((a) => (
                <tr key={a.id} data-testid={`admin-row-${a.id}`} className="hover:bg-gray-50">
                  <td className="px-4 py-3 max-w-md"><p className="font-medium text-nx-dark line-clamp-1">{a.title}</p></td>
                  <td className="px-4 py-3"><span className="text-xs font-bold uppercase" style={{ color: CATEGORY_META[a.category]?.color }}>{CATEGORY_META[a.category]?.label || a.category}</span></td>
                  <td className="px-4 py-3">
                    <span className={`text-[11px] font-bold uppercase px-2 py-1 rounded ${a.status === "published" ? "bg-green-100 text-green-700" : "bg-orange-100 text-orange-700"}`}>
                      {a.status === "published" ? "Publicado" : "Borrador"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">{formatDate(a.updated_at || a.date)}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-1">
                      {(can("publish") || can("unpublish")) && (
                        <button onClick={() => togglePublish(a)} data-testid={`toggle-publish-${a.id}`}
                          className="p-2 rounded hover:bg-gray-100 text-gray-500" title={a.status === "published" ? "Despublicar" : "Publicar"}>
                          {a.status === "published" ? <EyeOff size={16} /> : <Eye size={16} />}
                        </button>
                      )}
                      <Link to={`/admin/editar/${a.id}`} data-testid={`edit-${a.id}`} className="p-2 rounded hover:bg-gray-100 text-gray-500" title="Editar"><Pencil size={16} /></Link>
                      {can("delete") && (
                        <AlertDialog>
                          <AlertDialogTrigger asChild>
                            <button className="p-2 rounded hover:bg-red-50 text-red-500" data-testid={`delete-${a.id}`} title="Eliminar"><Trash2 size={16} /></button>
                          </AlertDialogTrigger>
                          <AlertDialogContent>
                            <AlertDialogHeader>
                              <AlertDialogTitle>¿Eliminar artículo?</AlertDialogTitle>
                              <AlertDialogDescription>Esta acción no se puede deshacer. Se eliminará “{a.title}”.</AlertDialogDescription>
                            </AlertDialogHeader>
                            <AlertDialogFooter>
                              <AlertDialogCancel>Cancelar</AlertDialogCancel>
                              <AlertDialogAction onClick={() => remove(a.id)} data-testid={`confirm-delete-${a.id}`} className="bg-red-600 hover:bg-red-700">Eliminar</AlertDialogAction>
                            </AlertDialogFooter>
                          </AlertDialogContent>
                        </AlertDialog>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AdminLayout>
  );
}
