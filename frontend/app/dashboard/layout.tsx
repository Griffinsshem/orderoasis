import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Restaurant Dashboard",
  robots: { index: false, follow: false },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
