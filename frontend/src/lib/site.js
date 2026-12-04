import { useEffect, useState } from "react";
import api from "@/lib/api";
import { SOCIALS } from "@/lib/constants";

let cache = null;
let pending = null;

// Redes oficiales: las direcciones se administran desde el panel
export function useSocials() {
  const [vals, setVals] = useState(cache);
  useEffect(() => {
    if (cache) return;
    pending = pending || api.get("/site-settings").then((r) => r.data.socials).catch(() => ({}));
    pending.then((v) => { cache = v; setVals(v); });
  }, []);
  return SOCIALS.map((s) => ({ ...s, url: (vals && vals[s.key]) || s.url || "" })).filter((s) => s.url);
}

export function resetSocialsCache() { cache = null; pending = null; }
