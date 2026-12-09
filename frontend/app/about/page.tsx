import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "About — OrderOasis" };

export default function AboutPage() {
  return (
    <StaticPage
      eyebrow="Company"
      title="About OrderOasis"
      intro="OrderOasis connects people in Nairobi with the restaurants they love, with fair pricing for kitchens and reliable delivery for everyone."
      sections={[
        { heading: "What we do", body: [
          "We run a food-delivery marketplace: browse nearby restaurants, build a cart, pay, and follow your order from kitchen to doorstep.",
          "Restaurants get a dashboard to manage menus and incoming orders, so they can focus on the food." ] },
        { heading: "What we care about", body: [
          "Honest pricing, with delivery fees and totals shown before you pay.",
          "Security by default: your account is protected with secure cookies and optional two-factor authentication.",
          "A calm, fast interface that gets out of the way." ] },
      ]}
    />
  );
}
