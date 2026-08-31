import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Plus, Trash2, Save, ArrowLeft, GripVertical } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import AdminLayout from "@/components/admin/AdminLayout";
import { CATEGORY_META, TYPE_LABELS } from "@/lib/constants";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";

const BLOCK_TYPES = [
  { value: "paragraph", label: "Párrafo" },
  { value: "subtitle", label: "Subtítulo" },
  { value: "quote", label: "Cita destacada" },
];

const emptyArticle = {
  title: "", subtitle: "", excerpt: "", content: [{ type: "paragraph", text: "" }],
  category: "actualidad", subcategory: "", author: "", author_role: "", author_avatar: "", author_bio: "",
  image: "", image_caption: "", gallery: [], video: "", sources: [], tags: [],
  featured: false, breaking: false, status: "draft", type: "noticia", is_demo: true,
};

export default function ArticleEditor() {
  const { id } = useParams();
  const editing = !!id;
  const navigate = useNavigate();
  const { can } = useAuth();
  const [form, setForm] = useState(emptyArticle);
  const [tagsInput, setTagsInput] = useState("");
  const [sourcesInput, setSourcesInput] = useState("");
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(editing);

  useEffect(() => {
    if (editing) {
      api.get(`/admin/articles/${id}`).then((r) => {
        const a = r.data;
        setForm({ ...emptyArticle, ...a, content: a.content?.length ? a.content : [{ type: "paragraph", text: "" }] });
        setTagsInput((a.tags || []).join(", "));
        setSourcesInput((a.sources || []).join(", "));
      }).catch(() => toast.error("No se pudo cargar el artículo")).finally(() => setLoading(false));
    }
  }, [id, editing]);

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  const setBlock = (i, k, v) => setForm((f) => {
    const content = [...f.content]; content[i] = { ...content[i], [k]: v }; return { ...f, content };
  });
  const addBlock = () => setForm((f) => ({ ...f, content: [...f.content, { type: "paragraph", text: "" }] }));
  const removeBlock = (i) => setForm((f) => ({ ...f, content: f.content.filter((_, idx) => idx !== i) }));

  const save = async (statusOverride) => {
    if (!form.title.trim()) { toast.error("El título es obligatorio"); return; }
    setSaving(true);
    const payload = {
      ...form,
      status: statusOverride || form.status,
      tags: tagsInput.split(",").map((t) => t.trim()).filter(Boolean),
      sources: sourcesInput.split(",").map((t) => t.trim()).filter(Boolean),
      gallery: form.image ? [form.image] : [],
    };
    try {
      if (editing) { await api.put(`/admin/articles/${id}`, payload); toast.success("Artículo actualizado"); }
      else { await api.post("/admin/articles", payload); toast.success("Artículo creado"); }
      navigate("/admin");
    } catch (e) { toast.error(e.response?.data?.detail || "No se pudo guardar"); }
    finally { setSaving(false); }
  };

  if (loading) return <AdminLayout title="Editor"><div className="text-gray-400">Cargando…</div></AdminLayout>;

  return (
    <AdminLayout title={editing ? "Editar artículo" : "Nuevo artículo"}>
      <button onClick={() => navigate("/admin")} className="flex items-center gap-2 text-sm text-gray-500 mb-6 hover:text-nx-dark" data-testid="editor-back"><ArrowLeft size={16} /> Volver al panel</button>

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_320px] gap-8">
        <div className="space-y-5" data-testid="article-editor-form">
          <div><Label>Título *</Label><Input value={form.title} onChange={(e) => set("title", e.target.value)} data-testid="editor-title" className="mt-1.5 text-lg" /></div>
          <div><Label>Bajada</Label><Textarea value={form.subtitle} onChange={(e) => set("subtitle", e.target.value)} data-testid="editor-subtitle" rows={2} className="mt-1.5" /></div>
          <div><Label>Extracto (excerpt)</Label><Input value={form.excerpt} onChange={(e) => set("excerpt", e.target.value)} data-testid="editor-excerpt" className="mt-1.5" /></div>

          <div className="border border-gray-200 rounded-lg p-5 bg-white">
            <div className="flex items-center justify-between mb-4"><Label className="text-base">Cuerpo de la nota</Label>
              <button onClick={addBlock} type="button" data-testid="editor-add-block" className="inline-flex items-center gap-1.5 text-xs font-bold text-nx-blue"><Plus size={14} /> Agregar bloque</button>
            </div>
            <div className="space-y-4">
              {form.content.map((b, i) => (
                <div key={i} className="flex gap-2 items-start" data-testid={`editor-block-${i}`}>
                  <GripVertical size={16} className="text-gray-300 mt-3" />
                  <div className="w-36 shrink-0">
                    <Select value={b.type} onValueChange={(v) => setBlock(i, "type", v)}>
                      <SelectTrigger className="h-9 text-xs"><SelectValue /></SelectTrigger>
                      <SelectContent>{BLOCK_TYPES.map((t) => <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>)}</SelectContent>
                    </Select>
                  </div>
                  <Textarea value={b.text} onChange={(e) => setBlock(i, "text", e.target.value)} rows={b.type === "paragraph" ? 3 : 2} className="flex-1" placeholder="Texto del bloque…" />
                  <button onClick={() => removeBlock(i)} type="button" className="p-2 text-red-400 hover:text-red-600 mt-1"><Trash2 size={15} /></button>
                </div>
              ))}
            </div>
          </div>

          <div><Label>URL de video (YouTube embed, opcional)</Label><Input value={form.video} onChange={(e) => set("video", e.target.value)} data-testid="editor-video" className="mt-1.5" placeholder="https://www.youtube.com/embed/…" /></div>
          <div><Label>Fuentes (separadas por coma)</Label><Input value={sourcesInput} onChange={(e) => setSourcesInput(e.target.value)} data-testid="editor-sources" className="mt-1.5" /></div>
        </div>

        {/* sidebar */}
        <aside className="space-y-5">
          <div className="border border-gray-200 rounded-lg p-5 bg-white space-y-4">
            <div className="flex gap-2">
              {can("publish") && (
                <button onClick={() => save("published")} disabled={saving} data-testid="editor-publish"
                  className="flex-1 nx-gradient-bg text-white font-bold py-2.5 rounded-md text-xs uppercase tracking-wider disabled:opacity-50">Publicar</button>
              )}
              <button onClick={() => save("draft")} disabled={saving} data-testid="editor-save-draft"
                className="flex-1 border border-gray-300 text-nx-dark font-bold py-2.5 rounded-md text-xs uppercase tracking-wider inline-flex items-center justify-center gap-1.5 disabled:opacity-50">
                <Save size={14} /> Borrador
              </button>
            </div>
            <p className="text-[11px] text-gray-400">{can("publish") ? "Podés publicar o guardar como borrador." : "Tu rol guarda borradores; la publicación queda sujeta a aprobación editorial."}</p>
          </div>

          <div className="border border-gray-200 rounded-lg p-5 bg-white space-y-4">
            <div><Label>Sección</Label>
              <Select value={form.category} onValueChange={(v) => set("category", v)}>
                <SelectTrigger className="mt-1.5" data-testid="editor-category"><SelectValue /></SelectTrigger>
                <SelectContent>{Object.entries(CATEGORY_META).map(([k, m]) => <SelectItem key={k} value={k}>{m.label}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div><Label>Subcategoría</Label><Input value={form.subcategory} onChange={(e) => set("subcategory", e.target.value)} data-testid="editor-subcategory" className="mt-1.5" /></div>
            <div><Label>Tipo</Label>
              <Select value={form.type} onValueChange={(v) => set("type", v)}>
                <SelectTrigger className="mt-1.5" data-testid="editor-type"><SelectValue /></SelectTrigger>
                <SelectContent>{Object.entries(TYPE_LABELS).map(([k, l]) => <SelectItem key={k} value={k}>{l}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div><Label>Etiquetas (separadas por coma)</Label><Input value={tagsInput} onChange={(e) => setTagsInput(e.target.value)} data-testid="editor-tags" className="mt-1.5" /></div>
            <div className="flex items-center gap-2"><Checkbox id="feat" checked={form.featured} onCheckedChange={(v) => set("featured", !!v)} data-testid="editor-featured" /><Label htmlFor="feat" className="font-normal">Noticia destacada / principal</Label></div>
            <div className="flex items-center gap-2"><Checkbox id="brk" checked={form.breaking} onCheckedChange={(v) => set("breaking", !!v)} data-testid="editor-breaking" /><Label htmlFor="brk" className="font-normal">Última hora</Label></div>
          </div>

          <div className="border border-gray-200 rounded-lg p-5 bg-white space-y-4">
            <div><Label>Imagen principal (URL)</Label><Input value={form.image} onChange={(e) => set("image", e.target.value)} data-testid="editor-image" className="mt-1.5" placeholder="https://…" /></div>
            {form.image && <img src={form.image} alt="preview" className="w-full rounded-md aspect-video object-cover" />}
            <div><Label>Epígrafe</Label><Input value={form.image_caption} onChange={(e) => set("image_caption", e.target.value)} data-testid="editor-caption" className="mt-1.5" /></div>
          </div>

          <div className="border border-gray-200 rounded-lg p-5 bg-white space-y-4">
            <div><Label>Autor</Label><Input value={form.author} onChange={(e) => set("author", e.target.value)} data-testid="editor-author" className="mt-1.5" /></div>
            <div><Label>Rol del autor</Label><Input value={form.author_role} onChange={(e) => set("author_role", e.target.value)} className="mt-1.5" /></div>
            <div><Label>Foto del autor (URL)</Label><Input value={form.author_avatar} onChange={(e) => set("author_avatar", e.target.value)} className="mt-1.5" /></div>
            <div><Label>Bio del columnista</Label><Textarea value={form.author_bio} onChange={(e) => set("author_bio", e.target.value)} rows={3} className="mt-1.5" /></div>
          </div>
        </aside>
      </div>
    </AdminLayout>
  );
}
