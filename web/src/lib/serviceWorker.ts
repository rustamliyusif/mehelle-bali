import { readFlag, STORAGE, writeFlag } from "./storage";

const SCRIPT = "/sw.js";
const RETRY_AFTER_MS = 7 * 24 * 60 * 60 * 1000;

function failedRecently(): boolean {
  return Date.now() - Number(readFlag(STORAGE.swFailed) ?? 0) < RETRY_AFTER_MS;
}

async function reachable(): Promise<boolean> {
  try {
    const res = await fetch(SCRIPT, { cache: "no-store" });
    return res.ok && !res.redirected && /javascript/.test(res.headers.get("content-type") ?? "");
  } catch {
    return false;
  }
}

export async function registerServiceWorker(): Promise<void> {
  if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator) || !navigator.onLine || failedRecently()) return;
  try {
    if (await navigator.serviceWorker.getRegistration("/")) return;
    if (!(await reachable())) return;
    await navigator.serviceWorker.register(SCRIPT, { scope: "/", updateViaCache: "none" }).catch(() => writeFlag(STORAGE.swFailed, String(Date.now())));
  } catch {}
}
