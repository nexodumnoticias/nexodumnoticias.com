import React, { useEffect, useState } from "react";
import api from "@/lib/api";

export default function TvAudit() {
  const [items, setItems] = useState([]);
  useEffect(() => { api.get("/admin/tv/audit").then((r) => setItems(r.data.items)).catch(() => {}); }, []);
  return (
    <div className="bg-white border rounded-lg overflow-hidden" data-testid="tv-audit">
      <table className="w-full text-sm">
        <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500"><tr><th className="px-4 py-3">Fecha</th><th className="px-4 py-3">Usuario</th><th className="px-4 py-3">Acción</th><th className="px-4 py-3">Detalle</th></tr></thead>
        <tbody>
          {items.map((a) => (
            <tr key={a.id} className="border-t" data-testid={`tv-audit-row-${a.id}`}>
              <td className="px-4 py-2.5 whitespace-nowrap text-gray-500">{new Date(a.at).toLocaleString("es-AR", { timeZone: "America/Argentina/Buenos_Aires" })}</td>
              <td className="px-4 py-2.5">{a.user_name} <span className="text-xs text-gray-400 uppercase">{a.role}</span></td>
              <td className="px-4 py-2.5 font-semibold">{a.action} <span className="text-xs text-gray-400 font-normal">{a.target_type}</span></td>
              <td className="px-4 py-2.5 text-gray-600">{a.detail}</td>
            </tr>
          ))}
          {!items.length && <tr><td colSpan={4} className="px-4 py-10 text-center text-gray-400">Sin registros todavía.</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
