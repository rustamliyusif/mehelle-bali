"use client";

import ErrorScreen from "@/components/ErrorScreen";
import { THEME_SCRIPT } from "@/lib/theme";
import "./globals.css";

export default function GlobalError() {
  return (
    <html lang="az" suppressHydrationWarning>
      <head>
        <title>Səhifə açılmadı — Məhəllə Balı</title>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body>
        <ErrorScreen onRetry={() => window.location.reload()} />
      </body>
    </html>
  );
}
