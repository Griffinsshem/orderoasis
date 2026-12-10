import { cache } from "react";

/**
 * Public site URL, used for canonical links, Open Graph, sitemap and robots.
 * Set NEXT_PUBLIC_SITE_URL in Vercel when a custom domain is added.
 */
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL ?? "https://orderoasis-seven.vercel.app"
).replace(/\/+$/, "");

export const SITE_NAME = "OrderOasis";
export const SITE_DESCRIPTION =
  "Premium food delivery in Nairobi. Order from the city's finest restaurants and have it delivered to your door.";

const BACKEND_URL = (process.env.BACKEND_URL ?? "").replace(/\/+$/, "");

export interface SeoRestaurant {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  cuisine_type: string | null;
  address: string | null;
  city: string | null;
  logo_url: string | null;
  cover_url: string | null;
  rating: number;
  review_count: number;
}

/** Server-side fetch of the public API. Returns null on any failure so builds never break. */
async function api<T>(path: string): Promise<T | null> {
  if (!BACKEND_URL) return null;
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1${path}`, {
      next: { revalidate: 3600 },
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const getRestaurantForSeo = cache((slug: string) =>
  api<SeoRestaurant>(`/restaurants/${encodeURIComponent(slug)}`)
);

export async function getAllRestaurantsForSeo(): Promise<SeoRestaurant[]> {
  const data = await api<{ items: SeoRestaurant[] }>("/restaurants/?per_page=50");
  return data?.items ?? [];
}
