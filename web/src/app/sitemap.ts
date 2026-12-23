import type { MetadataRoute } from "next";
import { MEHELLE } from "@/lib/mehelle/data";
import { SITE_URL } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    { url: `${SITE_URL}/`, changeFrequency: "weekly", priority: 1 },
    { url: `${SITE_URL}/haqqinda`, changeFrequency: "monthly", priority: 0.6 },
    { url: `${SITE_URL}/mehelle`, lastModified: MEHELLE.computed_at, changeFrequency: "monthly", priority: 0.8 },
    ...MEHELLE.items.map((u) => ({ url: `${SITE_URL}/mehelle/${u.slug}`, lastModified: MEHELLE.computed_at, changeFrequency: "monthly" as const, priority: 0.7 })),
  ];
}
