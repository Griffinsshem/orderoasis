import type { Metadata } from "next";
import { SITE_URL, getRestaurantForSeo } from "@/lib/site";

type Props = { params: { slug: string }; children: React.ReactNode };

export async function generateMetadata({ params }: Omit<Props, "children">): Promise<Metadata> {
  const r = await getRestaurantForSeo(params.slug);
  if (!r) return { title: "Restaurant" };

  const cuisine = r.cuisine_type ? `${r.cuisine_type} restaurant` : "Restaurant";
  const title = `${r.name} — ${cuisine} in ${r.city ?? "Nairobi"}`;
  const description =
    r.description?.slice(0, 160) ?? `Order from ${r.name} with OrderOasis delivery.`;
  const image = r.cover_url ?? r.logo_url ?? undefined;

  return {
    title,
    description,
    alternates: { canonical: `/restaurants/${r.slug}` },
    openGraph: {
      title,
      description,
      type: "website",
      url: `${SITE_URL}/restaurants/${r.slug}`,
      ...(image ? { images: [{ url: image }] } : {}),
    },
  };
}

export default async function RestaurantLayout({ params, children }: Props) {
  const r = await getRestaurantForSeo(params.slug);

  const jsonLd = r && {
    "@context": "https://schema.org",
    "@type": "Restaurant",
    name: r.name,
    url: `${SITE_URL}/restaurants/${r.slug}`,
    description: r.description ?? undefined,
    servesCuisine: r.cuisine_type ?? undefined,
    image: r.cover_url ?? r.logo_url ?? undefined,
    address: {
      "@type": "PostalAddress",
      streetAddress: r.address ?? undefined,
      addressLocality: r.city ?? "Nairobi",
      addressCountry: "KE",
    },
    ...(r.review_count > 0
      ? {
          aggregateRating: {
            "@type": "AggregateRating",
            ratingValue: r.rating,
            reviewCount: r.review_count,
          },
        }
      : {}),
  };

  return (
    <>
      {jsonLd && (
        <script
          type="application/ld+json"
          // "<" is escaped so restaurant text can never close the script tag.
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
        />
      )}
      {children}
    </>
  );
}
