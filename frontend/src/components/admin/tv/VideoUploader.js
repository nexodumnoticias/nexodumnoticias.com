import React, { useRef, useState } from "react";
import { Upload, Loader2 } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiErrorDetail } from "@/lib/api";
import { Progress } from "@/components/ui/progress";

const CHUNK = 4 * 1024 * 1024;

function readMeta(file) {
  return new Promise((resolve) => {
    const v = document.createElement("video");
    v.preload = "metadata";
    v.onloadedmetadata = () => {
      resolve({ duration: Math.round(v.duration) || 0, width: v.videoWidth || 0, height: v.videoHeight || 0 });
      URL.revokeObjectURL(v.src);
    };
    v.onerror = () => resolve({ duration: 0, width: 0, height: 0 });
    v.src = URL.createObjectURL(file);
  });
}

// Subida por partes de MP4/WEBM al almacenamiento del sitio
export default function VideoUploader({ onUploaded }) {
  const ref = useRef(null);
  const [progress, setProgress] = useState(null);

  const handle = async (file) => {
    if (!file) return;
    try {
      setProgress(0);
      const meta = await readMeta(file);
      const { data } = await api.post("/admin/tv/upload/init", { filename: file.name, size: file.size });
      const total = Math.ceil(file.size / CHUNK);
      for (let i = 0; i < total; i += 1) {
        const fd = new FormData();
        fd.append("upload_id", data.upload_id);
        fd.append("index", String(i));
        fd.append("file", file.slice(i * CHUNK, (i + 1) * CHUNK), "chunk");
        await api.post("/admin/tv/upload/chunk", fd);
        setProgress(Math.round(((i + 1) / total) * 95));
      }
      const res = await api.post("/admin/tv/upload/complete", { upload_id: data.upload_id });
      setProgress(100);
      onUploaded({ url: res.data.url, path: res.data.path, ...meta, size: file.size, filename: file.name });
      toast.success("Video subido");
    } catch (e) {
      toast.error(formatApiErrorDetail(e.response?.data?.detail) || "No se pudo subir el video");
    } finally { setTimeout(() => setProgress(null), 600); }
  };

  return (
    <div data-testid="tv-video-uploader">
      <input ref={ref} type="file" accept="video/mp4,video/webm" className="hidden" data-testid="tv-video-file-input"
        onChange={(e) => handle(e.target.files?.[0])} />
      {progress === null ? (
        <button type="button" onClick={() => ref.current?.click()} data-testid="tv-video-upload-btn"
          className="w-full border-2 border-dashed rounded-md py-6 text-sm text-gray-500 hover:border-nx-orange hover:text-nx-orange flex flex-col items-center gap-2 transition-colors">
          <Upload size={20} />Subir archivo MP4 / WEBM (máx. 300 MB)
        </button>
      ) : (
        <div className="py-4" data-testid="tv-video-upload-progress">
          <p className="flex items-center gap-2 text-sm text-gray-600 mb-2"><Loader2 size={14} className="animate-spin" />Subiendo… {progress}%</p>
          <Progress value={progress} />
        </div>
      )}
    </div>
  );
}
