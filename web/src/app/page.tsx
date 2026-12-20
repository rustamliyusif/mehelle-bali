import { Suspense } from "react";
import App from "@/components/App";

function Loading() {
  return (
    <div className="flex h-dvh w-full items-center justify-center bg-gray-100 text-sm text-gray-600">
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
