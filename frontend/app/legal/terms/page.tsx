import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Terms of Service — OrderOasis" };

export default function TermsPage() {
  return (
    <StaticPage
      eyebrow="Legal"
      title="Terms of Service"
      intro="By creating an account or placing an order on OrderOasis you agree to these terms."
      updated="December 2026"
      sections={[
        { heading: "Using the service", body: [
          "You must provide accurate information and keep your login details secure. You are responsible for activity on your account." ] },
        { heading: "Orders and payment", body: [
          "Prices, delivery fees and totals are shown before you confirm an order. Restaurants set their own menus and prices.",
          "Once a restaurant has started preparing an order it may no longer be possible to cancel it." ] },
        { heading: "Restaurants", body: [
          "Restaurant partners are responsible for the accuracy of their menus, allergen information and food quality." ] },
        { heading: "Acceptable use", body: [
          "Do not misuse the platform, attempt to access other users' data, or interfere with its operation. We may suspend accounts that do." ] },
        { heading: "Changes", body: [
          "We may update these terms from time to time. Continued use of the service after an update means you accept the new terms." ] },
      ]}
    />
  );
}
