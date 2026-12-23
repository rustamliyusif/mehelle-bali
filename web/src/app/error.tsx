"use client";

import ErrorScreen from "@/components/ErrorScreen";

export default function ErrorPage() {
  return <ErrorScreen onRetry={() => window.location.reload()} />;
}
