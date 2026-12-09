import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Careers — OrderOasis" };

export default function CareersPage() {
  return (
    <StaticPage
      eyebrow="Company"
      title="Careers"
      intro="We're a small team building food delivery for Nairobi. We don't have open roles listed right now, but we're always glad to hear from people who care about craft."
      sections={[
        { heading: "How we work", body: [
          "Small teams, clear ownership, and shipping in small steps.",
          "We value people who sweat the details, whether that's an API contract or a loading state." ] },
        { heading: "Open roles", body: [ "No open roles at the moment. Check back soon." ] },
      ]}
    />
  );
}
