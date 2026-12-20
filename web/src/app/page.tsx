import { Suspense } from "react";
import App from "@/components/App";
import AppShell from "@/components/AppShell";
import { SITE_TITLE } from "@/lib/site";

export default function Page() {
  return (
    <>
      <h1 className="sr-only">{SITE_TITLE}</h1>
      <Suspense fallback={<AppShell />}>
        <App />
      </Suspense>
    </>
  );
}
