import type { MetadataRoute } from "next";
import { SITE_URL, getAllRestaurantsForSeo } from "@/lib/site";

export const revalidate = 3600;

const STATIC_PAGES: { path: string; priority: number }[] = [
  { path: "", priority: 1 },
  { path: "/restaurants", priority: 0.9 },
  { path: "/about", priority: 0.5 },
  { path: "/partner", priority: 0.5 },
  { path: "/careers", priority: 0.4 },
  { path: "/blog", priority: 0.4 },
  { path: "/legal/privacy", priority: 0.2 },
  { path: "/legal/terms", priority: 0.2 },
  { path: "/legal/cookies", priority: 0.2 },
];

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const now = new Date();
  const restaurants = await getAllRestaurantsForSeo();

  return [
    ...STATIC_PAGES.map((p) => ({
      url: `${SITE_URL}${p.path}`,
      lastModified: now,
      changeFrequency: "weekly" as const,
      priority: p.priority,
    })),
    ...restaurants.map((r) => ({
      url: `${SITE_URL}/restaurants/${r.slug}`,
      lastModified: now,
      changeFrequency: "daily" as const,
      priority: 0.8,
    })),
  ];
}
