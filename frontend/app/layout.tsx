import type { Metadata, Viewport } from "next";
import { Playfair_Display, Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers";
import { Navbar } from "@/components/layout/navbar";
import { CartDrawer } from "@/components/cart/cart-drawer";
import { ServerWakeNotice } from "@/components/layout/server-wake-notice";
import { SITE_URL, SITE_NAME, SITE_DESCRIPTION } from "@/lib/site";

const displayFont = Playfair_Display({
  subsets: ["latin"],
  variable: "--font-display",
  display: "swap",
  weight: ["400", "500", "600", "700", "800", "900"],
  style: ["normal", "italic"],
});

const bodyFont = Inter({
  subsets: ["latin"],
  variable: "--font-body",
  display: "swap",
});

const monoFont = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
  weight: ["400", "500"],
});

export const viewport: Viewport = {
  themeColor: "#04040a",
};

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "OrderOasis — Premium Food Delivery",
    template: "%s | OrderOasis",
  },
  description: SITE_DESCRIPTION,
  keywords: ["food delivery", "nairobi", "restaurants", "premium", "orderoasis"],
  authors: [{ name: "OrderOasis" }],
  creator: "OrderOasis",
  openGraph: {
    type: "website",
    locale: "en_KE",
    url: SITE_URL,
    siteName: SITE_NAME,
    title: "OrderOasis — Premium Food Delivery",
    description: "Experience culinary excellence delivered to your door.",
  },
  twitter: {
    card: "summary_large_image",
    title: "OrderOasis",
    description: "Premium food delivery in Nairobi.",
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${displayFont.variable} ${bodyFont.variable} ${monoFont.variable}`}
      suppressHydrationWarning
    >
      <body className="bg-obsidian-950 text-white antialiased">
        <Providers>
          <Navbar />
          <main className="min-h-screen">{children}</main>
          <CartDrawer />
          <ServerWakeNotice />
        </Providers>
      </body>
    </html>
  );
}
