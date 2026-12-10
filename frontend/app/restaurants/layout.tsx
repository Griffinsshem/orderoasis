import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Explore Restaurants in Nairobi",
  description:
    "Browse Nairobi's best restaurants by cuisine and order food delivery with OrderOasis.",
  alternates: { canonical: "/restaurants" },
};

export default function RestaurantsLayout({ children }: { children: React.ReactNode }) {
  return children;
}
