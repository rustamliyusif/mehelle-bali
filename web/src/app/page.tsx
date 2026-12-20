import { Suspense } from "react";
import App from "@/components/App";

function Loading() {
  return (
    <div className="flex h-dvh w-full items-center justify-center gap-2 bg-bg text-sm text-fg-muted" role="status">
      <span className="spinner" aria-hidden="true" />
      Xəritə yüklənir…
    </div>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <App />
    </Suspense>
  );
}
