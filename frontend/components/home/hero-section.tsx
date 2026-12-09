"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";

export function HeroSection() {
  const router = useRouter();
  const [query, setQuery] = useState("");

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    router.push(
      query.trim()
        ? `/restaurants?search=${encodeURIComponent(query.trim())}`
        : "/restaurants"
    );
  }

  return (
    <section className="relative overflow-hidden flex items-center justify-center min-h-[85vh]">
      {/* Static background */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 80% 60% at 50% 35%, rgba(245,158,11,0.09) 0%, transparent 70%)",
        }}
      />
      <div
        className="absolute inset-0 opacity-[0.025] pointer-events-none"
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.4) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.4) 1px,transparent 1px)",
          backgroundSize: "80px 80px",
        }}
      />

      {/* Content — top padding keeps it clear of the 64px fixed navbar */}
      <div className="relative z-10 flex flex-col items-center text-center px-6 pt-32 pb-20 max-w-4xl mx-auto">
        <p className="text-gold-500 text-[11px] font-semibold tracking-[0.18em] uppercase mb-8">
          Premium food delivery in Nairobi
        </p>

        <h1
          className="font-display font-black leading-[0.95] tracking-tight mb-6"
          style={{ fontSize: "clamp(3.5rem, 10vw, 7rem)" }}
        >
          Culinary
          <br />
          <span className="text-gradient-gold">Excellence</span>
          <br />
          Delivered
        </h1>

        <p className="text-white/50 text-lg sm:text-xl max-w-md mx-auto leading-relaxed mb-10">
          Nairobi&apos;s finest restaurants. Extraordinary flavours. Delivered with
          precision to your door.
        </p>

        <form onSubmit={handleSearch} className="w-full max-w-lg mx-auto mb-8">
          <div className="relative glass rounded-2xl border border-white/[0.08] focus-within:border-gold-500/30 transition-colors duration-200">
            <Search
              size={16}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-white/25 pointer-events-none"
            />
            <input
              type="text"
              placeholder="Search restaurants or cuisines…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full bg-transparent pl-11 pr-28 py-4 text-white placeholder:text-white/25 outline-none text-sm"
            />
            <button
              type="submit"
              className="absolute right-2 top-1/2 -translate-y-1/2 btn-gold text-xs px-4 py-2.5 rounded-xl"
            >
              Search
            </button>
          </div>
        </form>

        <div className="flex items-center justify-center gap-3 flex-wrap">
          <Link href="/restaurants" className="btn-gold">
            Browse Restaurants
          </Link>
          <Link href="/auth/register" className="btn-ghost">
            Create Account
          </Link>
        </div>
      </div>
    </section>
  );
}
