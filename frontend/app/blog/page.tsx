import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Blog — OrderOasis" };

export default function BlogPage() {
  return (
    <StaticPage
      eyebrow="Company"
      title="Blog"
      intro="Product updates and stories from the OrderOasis kitchen are on the way."
      sections={[
        { heading: "No posts yet", body: [ "We haven't published anything yet. Check back soon." ] },
      ]}
    />
  );
}
