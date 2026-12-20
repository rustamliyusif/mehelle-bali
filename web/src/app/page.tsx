import { Suspense } from "react";
import App from "@/components/App";
import AppShell from "@/components/AppShell";
import { SITE_TITLE } from "@/lib/site";

export default function Page() {
  return (
    <>
      <header className="sr-only">
        <h1>{SITE_TITLE}</h1>
      </header>
      <Suspense fallback={<AppShell />}>
        <App />
      </Suspense>
    </>
  );
}
