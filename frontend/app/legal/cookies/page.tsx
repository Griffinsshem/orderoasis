import type { Metadata } from "next";
import { StaticPage } from "@/components/layout/static-page";

export const metadata: Metadata = { title: "Cookie Policy — OrderOasis" };

export default function CookiesPage() {
  return (
    <StaticPage
      eyebrow="Legal"
      title="Cookie Policy"
      intro="OrderOasis uses a small number of cookies and browser storage that are needed for the site to work."
      updated="December 2026"
      sections={[
        { heading: "Essential cookies", body: [
          "Access and refresh cookies keep you signed in. They are httpOnly, so scripts on the page cannot read them.",
          "A short-lived cookie is used during two-factor sign-in." ] },
        { heading: "Browser storage", body: [
          "We store your basic account details and your cart in your browser so the interface can load quickly between visits." ] },
        { heading: "Analytics and advertising", body: [
          "We do not use advertising cookies." ] },
        { heading: "Managing cookies", body: [
          "You can clear or block cookies in your browser settings. Blocking essential cookies will prevent you from signing in." ] },
      ]}
    />
  );
}
