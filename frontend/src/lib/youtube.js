export const YT_STATES = {
  pending: { label: "Pendiente", cls: "bg-gray-100 text-gray-700" },
  processing: { label: "Procesando", cls: "bg-blue-100 text-blue-700" },
  published: { label: "Publicado", cls: "bg-green-100 text-green-700" },
  error: { label: "Error", cls: "bg-red-100 text-red-700" },
  review: { label: "Requiere revisión", cls: "bg-amber-100 text-amber-800" },
};

export const PRIVACY_LABELS = { private: "Privado", unlisted: "No listado", public: "Público" };

export const fmtDate = (iso) =>
  iso ? new Date(iso).toLocaleString("es-AR", { timeZone: "America/Argentina/Buenos_Aires", dateStyle: "short", timeStyle: "short" }) : "—";
