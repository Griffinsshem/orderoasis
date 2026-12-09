import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Privacy Policy — OrderOasis" };

export default function PrivacyPage() {
  return (
    <StaticPage
      eyebrow="Legal"
      title="Privacy Policy"
      intro="This policy explains what personal information OrderOasis collects, why, and the choices you have."
      updated="December 2026"
      sections={[
        { heading: "Information we collect", body: [
          "Account details you provide: name, email address, phone number and password (stored only as a salted hash).",
          "Order details: items, delivery address, order status and payment status.",
          "Technical data needed to run the service, such as session cookies." ] },
        { heading: "How we use it", body: [
          "To create and secure your account, process and deliver orders, and send service messages such as email verification and password resets.",
          "We do not sell your personal information." ] },
        { heading: "Sharing", body: [
          "We share order details with the restaurant and delivery partner fulfilling your order, and with service providers that help us operate the platform, under appropriate safeguards." ] },
        { heading: "Your choices", body: [
          "You can view and update your profile at any time from your account, change your password, and enable two-factor authentication." ] },
        { heading: "Security", body: [
          "Sessions use httpOnly cookies, and sensitive actions are rate limited. No system is perfectly secure, so please use a strong, unique password." ] },
      ]}
    />
  );
}
