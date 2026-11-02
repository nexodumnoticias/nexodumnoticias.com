import React from "react";
import AdminLayout from "@/components/admin/AdminLayout";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { useAuth } from "@/context/AuthContext";
import TvControl from "@/components/admin/tv/TvControl";
import TvSlots from "@/components/admin/tv/TvSlots";
import TvPrograms from "@/components/admin/tv/TvPrograms";
import TvVideos from "@/components/admin/tv/TvVideos";
import TvApprovals from "@/components/admin/tv/TvApprovals";
import TvSettings from "@/components/admin/tv/TvSettings";
import TvAudit from "@/components/admin/tv/TvAudit";
import TvInfra from "@/components/admin/tv/TvInfra";
import TvPlayout from "@/components/admin/tv/TvPlayout";

const TABS = [
  ["control", "Control de emisión", TvControl, "tv_view"],
  ["grilla", "Grilla", TvSlots, "tv_view"],
  ["programas", "Programas", TvPrograms, "tv_view"],
  ["videoteca", "Videoteca y continuidad", TvVideos, "tv_view"],
  ["aprobaciones", "Aprobaciones", TvApprovals, "tv_manage"],
  ["configuracion", "Configuración técnica", TvSettings, "tv_admin"],
  ["registro", "Registro", TvAudit, "tv_manage"],
  ["emision", "Emisión 24/7", TvPlayout, "tv_manage"],
  ["infraestructura", "Infraestructura 24/7", TvInfra, "tv_view"],
];

export default function TvAdmin() {
  const { can } = useAuth();
  const tabs = TABS.filter((t) => can(t[3]));
  if (!tabs.length) return <AdminLayout title="NEXODUM TV"><p className="text-gray-500">No tenés acceso a NEXODUM TV.</p></AdminLayout>;
  return (
    <AdminLayout title="NEXODUM TV">
      <Tabs defaultValue="control" data-testid="tv-admin">
        <TabsList className="flex-wrap h-auto mb-6">
          {tabs.map(([k, l]) => <TabsTrigger key={k} value={k} data-testid={`tv-tab-${k}`}>{l}</TabsTrigger>)}
        </TabsList>
        {tabs.map(([k, , C]) => <TabsContent key={k} value={k}><C /></TabsContent>)}
      </Tabs>
    </AdminLayout>
  );
}
