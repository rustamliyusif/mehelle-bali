import { Suspense } from "react";
import App from "@/components/App";

function Loading() {
  return (
    <div className="flex h-dvh w-full items-center justify-center bg-surface-2 text-sm text-fg-muted">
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
