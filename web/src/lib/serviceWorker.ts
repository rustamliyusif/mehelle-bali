const SCRIPT = "/sw.js";

async function reachable(): Promise<boolean> {
  try {
    const res = await fetch(SCRIPT, { cache: "no-store" });
    return res.ok && !res.redirected && /javascript/.test(res.headers.get("content-type") ?? "");
  } catch {
    return false;
  }
}

export async function registerServiceWorker(): Promise<void> {
  if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator) || !navigator.onLine) return;
  try {
    if (await navigator.serviceWorker.getRegistration("/")) return;
    if (!(await reachable())) return;
    await navigator.serviceWorker.register(SCRIPT, { scope: "/", updateViaCache: "none" });
  } catch {}
}
