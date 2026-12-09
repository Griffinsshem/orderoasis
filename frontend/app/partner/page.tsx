import type { Metadata } from "next";
import Link from "next/link";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Partner with us — OrderOasis" };

export default function PartnerPage() {
  return (
    <StaticPage
        eyebrow="Company"
        title="Partner with OrderOasis"
        intro="Run a restaurant in Nairobi? List your menu, receive orders in a live dashboard, and reach customers who are hungry right now."
        sections={[
          { heading: "What you get", body: [
            "A restaurant dashboard to manage your menu and track incoming orders in real time.",
            "Customer-facing pages with your menu, photos, hours and delivery details.",
            "Order status updates that keep customers informed without phone calls." ] },
          { heading: "How to get started", body: [
            "Create an account to get started. Restaurant owners manage their menu and orders from the dashboard." ] },
        ]}
    >
      <Link href="/auth/register" className="btn-gold inline-block">Create an account</Link>
    </StaticPage>
  );
}
