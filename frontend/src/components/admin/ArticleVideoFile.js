import React from "react";
import { Trash2, Youtube } from "lucide-react";
import VideoUploader from "@/components/admin/tv/VideoUploader";
import { mediaSrc, fmtDuration } from "@/lib/tv";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";

const YT_LABEL = { pending: "Pendiente", processing: "Procesando", published: "Publicado", error: "Error", review: "Requiere revisión" };

// Video propio de la nota (archivo autorizado), fuente para la publicación automática en YouTube
export default function ArticleVideoFile({ form, set }) {
  const vf = form.video_file || {};
  const vertical = vf.height > vf.width;
  const yt = form.youtube;
  return (
    <div className="border border-gray-200 rounded-lg p-5 bg-white space-y-3" data-testid="editor-video-file">
      <div>
        <Label>Video propio (archivo)</Label>
        <p className="text-xs text-gray-500 mt-1">Solo material propio o con autorización de redistribución. Es el que se publica en YouTube.</p>
      </div>
      {vf.url ? (
        <div className="space-y-2">
          <video src={mediaSrc(vf.url)} controls preload="metadata" className={`rounded-md bg-black ${vertical ? "max-h-80" : "w-full"}`} data-testid="editor-video-file-preview" />
          <div className="flex flex-wrap items-center gap-2 text-xs text-gray-600">
            <span data-testid="editor-video-file-info">{vf.filename} · {fmtDuration(vf.duration)} · {vf.width}×{vf.height}</span>
            <span className="px-2 py-0.5 rounded bg-gray-100 font-semibold" data-testid="editor-video-file-format">
              {vertical ? (vf.duration <= 180 ? "Vertical · apto Shorts" : "Vertical") : "Horizontal"}
            </span>
            <button type="button" onClick={() => set("video_file", {})} className="ml-auto inline-flex items-center gap-1 text-red-600 font-semibold" data-testid="editor-video-file-remove">
              <Trash2 size={13} />Quitar
            </button>
          </div>
        </div>
      ) : (
        <VideoUploader onUploaded={(v) => set("video_file", v)} />
      )}
      <label className="flex items-start gap-2 text-sm cursor-pointer">
        <Checkbox checked={!!form.video_rights} onCheckedChange={(v) => set("video_rights", !!v)} data-testid="editor-video-rights" className="mt-0.5" />
        <span>Declaro que NEXODUM tiene los derechos o la autorización para publicar y redistribuir este video.</span>
      </label>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div><Label className="text-xs">Titular de derechos / autorización</Label><Input value={form.video_rights_holder} onChange={(e) => set("video_rights_holder", e.target.value)} placeholder="NEXODUM Noticias" data-testid="editor-video-rights-holder" className="mt-1" /></div>
        <div><Label className="text-xs">Crédito de imágenes</Label><Input value={form.video_credit} onChange={(e) => set("video_credit", e.target.value)} placeholder="Cámara: …" data-testid="editor-video-credit" className="mt-1" /></div>
      </div>
      {yt?.status && (
        <p className="flex items-center gap-2 text-xs text-gray-600" data-testid="editor-youtube-status">
          <Youtube size={14} className="text-red-600" />YouTube: <strong>{YT_LABEL[yt.status] || yt.status}</strong>
          {yt.url && <a href={yt.url} target="_blank" rel="noreferrer" className="text-nx-blue underline">ver video</a>}
        </p>
      )}
    </div>
  );
}
