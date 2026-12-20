"use client";

import { useEffect } from "react";
import { useToast } from "@/lib/toast";

export default function PwaRegister() {
  const toast = useToast();
  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch(() => {});
    }
    const off = () => toast({ kind: "error", text: "İnternet bağlantısı kəsildi. Bağlantı bərpa olunanda xəritə yenilənəcək." });
    const on = () => toast({ kind: "success", text: "İnternet bərpa olundu" });
    window.addEventListener("offline", off);
    window.addEventListener("online", on);
    return () => {
      window.removeEventListener("offline", off);
      window.removeEventListener("online", on);
    };
  }, [toast]);
  return null;
}
