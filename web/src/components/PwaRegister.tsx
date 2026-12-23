"use client";

import { useEffect } from "react";
import { registerServiceWorker } from "@/lib/serviceWorker";
import { useToast } from "@/lib/toast";

export default function PwaRegister() {
  const toast = useToast();
  useEffect(() => {
    const register = () => void registerServiceWorker();
    if (document.readyState === "complete") register();
    else window.addEventListener("load", register, { once: true });
    const off = () => toast({ kind: "error", text: "İnternet bağlantısı kəsildi. Bağlantı bərpa olunanda xəritə yenilənəcək." });
    const on = () => toast({ kind: "success", text: "İnternet bərpa olundu" });
    window.addEventListener("offline", off);
    window.addEventListener("online", on);
    return () => {
      window.removeEventListener("load", register);
      window.removeEventListener("offline", off);
      window.removeEventListener("online", on);
    };
  }, [toast]);
  return null;
}
