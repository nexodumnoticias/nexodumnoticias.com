import React, { useEffect, useState } from "react";
import { Save, Youtube, Instagram, Facebook, Twitter, Music2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { resetSocialsCache } from "@/lib/site";
import AdminLayout from "@/components/admin/AdminLayout";
import { Input } from "@/components/ui/input";

const NETS = [
  { key: "youtube", label: "YouTube", icon: Youtube, ph: "https://www.youtube.com/@nexodumnoticias" },
  { key: "instagram", label: "Instagram", icon: Instagram, ph: "https://www.instagram.com/…" },
  { key: "facebook", label: "Facebook", icon: Facebook, ph: "https://www.facebook.com/…" },
  { key: "tiktok", label: "TikTok", icon: Music2, ph: "https://www.tiktok.com/@…" },
  { key: "x", label: "X", icon: Twitter, ph: "https://x.com/…" },
];

export default function AdminSocials() {
  const [f, setF] = useState(null);
  useEffect(() => { api.get("/site-settings").then((r) => setF(r.data.socials)).catch(() => setF({})); }, []);
  const save = async () => {
    try { const r = await api.put("/admin/site-settings/socials", f); setF(r.data.socials); resetSocialsCache(); toast.success("Redes guardadas: ya se ven en el encabezado y el pie"); }
    catch (e) { toast.error(formatApiErrorDetail(e.response?.data?.detail) || "No se pudo guardar"); }
  };
  return (
    <AdminLayout title="Redes sociales">
      <div className="bg-white border border-gray-200 rounded-lg p-6 max-w-2xl" data-testid="admin-socials">
        <p className="text-sm text-gray-500 mb-5">Las redes con enlace aparecen en el encabezado y el pie del sitio. Dejá vacío el campo de una red para ocultarla.</p>
        {f && NETS.map(({ key, label, icon: Icon, ph }) => (
          <label key={key} className="flex items-center gap-3 mb-3">
            <Icon size={18} className="text-gray-500 shrink-0" /><span className="w-24 text-sm font-semibold text-gray-700">{label}</span>
            <Input value={f[key] || ""} placeholder={ph} onChange={(e) => setF({ ...f, [key]: e.target.value })} data-testid={`socials-${key}`} />
          </label>
        ))}
        <button onClick={save} data-testid="socials-save" className="mt-3 inline-flex items-center gap-2 bg-nx-dark hover:bg-nx-orange text-white px-5 py-2.5 rounded-md text-sm font-semibold"><Save size={15} />Guardar</button>
      </div>
    </AdminLayout>
  );
}
