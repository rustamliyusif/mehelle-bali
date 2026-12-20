import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin", "latin-ext"],
  display: "swap",
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: "Məhəllə Balı — Bakı məhəllələrinin şəffaf balı",
  description:
    "Bakı və Abşeronda istənilən ünvan üçün 0–100 arası bal: nəqliyyat, təhsil, gündəlik ehtiyac, yaşıllıq, səs-küy və istilik. Açıq data: OpenStreetMap və peyk.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="az" className={`${inter.variable} h-full antialiased`}>
      <body className="h-full">{children}</body>
    </html>
  );
}
