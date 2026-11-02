import React from "react";
import { Send, Check, X, Pencil, Trash2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { TV_STATUS } from "@/lib/tv";

export function StatusPill({ status, note }) {
  const s = TV_STATUS[status] || TV_STATUS.draft;
  return (
    <span title={note || ""} data-testid="tv-status-pill" className={`text-[10px] font-bold uppercase px-2 py-1 rounded whitespace-nowrap ${s.cls}`}>{s.label}</span>
  );
}

const Btn = ({ onClick, title, testid, children, cls = "text-gray-500 hover:text-nx-dark hover:bg-gray-100" }) => (
  <button type="button" onClick={onClick} title={title} data-testid={testid} className={`p-1.5 rounded transition-colors ${cls}`}>{children}</button>
);

export default function TvItemActions({ item, onEdit, onAction, prefix }) {
  const { user, can } = useAuth();
  const own = item.created_by === user?.id;
  const canEdit = can("tv_manage") || (can("tv_prepare") && own);
  const canDelete = can("tv_admin") || (own && item.status !== "approved");
  const reject = () => { const note = window.prompt("Motivo del rechazo (opcional):") ?? null; if (note !== null) onAction(item.id, "reject", { note }); };
  return (
    <div className="flex items-center justify-end gap-0.5">
      {canEdit && <Btn onClick={() => onEdit(item)} title="Editar" testid={`${prefix}-edit-${item.id}`}><Pencil size={15} /></Btn>}
      {can("tv_prepare") && !can("tv_admin") && ["draft", "rejected"].includes(item.status) && canEdit && (
        <Btn onClick={() => onAction(item.id, "submit")} title="Enviar a aprobación" testid={`${prefix}-submit-${item.id}`} cls="text-violet-600 hover:bg-violet-50"><Send size={15} /></Btn>
      )}
      {can("tv_admin") && item.status !== "approved" && (
        <Btn onClick={() => onAction(item.id, "approve")} title="Aprobar" testid={`${prefix}-approve-${item.id}`} cls="text-green-600 hover:bg-green-50"><Check size={15} /></Btn>
      )}
      {can("tv_admin") && item.status !== "rejected" && (
        <Btn onClick={reject} title="Rechazar / retirar del aire" testid={`${prefix}-reject-${item.id}`} cls="text-amber-600 hover:bg-amber-50"><X size={15} /></Btn>
      )}
      {canDelete && (
        <Btn onClick={() => window.confirm("¿Eliminar definitivamente?") && onAction(item.id, "delete")} title="Eliminar" testid={`${prefix}-delete-${item.id}`} cls="text-red-500 hover:bg-red-50"><Trash2 size={15} /></Btn>
      )}
    </div>
  );
}
