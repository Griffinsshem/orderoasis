"use client";

import { useRef, useEffect, useState } from "react";
import { motion, useScroll, useTransform, AnimatePresence } from "framer-motion";
import Link from "next/link";
import { Search, ChevronDown, Star, Flame, Clock } from "lucide-react";
import { useRouter } from "next/navigation";

const HERO_WORDS = ["Excellence", "Luxury", "Perfection", "Artistry"];

export function HeroSection() {
  const router  = useRouter();
  const heroRef = useRef<HTMLDivElement>(null);
  const [wordIdx, setWordIdx] = useState(0);
  const [query,   setQuery]   = useState("");

  const { scrollYProgress } = useScroll({
    target: heroRef,
    offset: ["start start", "end start"],
  });
  const y       = useTransform(scrollYProgress, [0, 1], ["0%", "25%"]);
  const opacity = useTransform(scrollYProgress, [0, 0.5], [1, 0]);

  useEffect(() => {
    const id = setInterval(() => setWordIdx((i) => (i + 1) % HERO_WORDS.length), 2800);
    return () => clearInterval(id);
  }, []);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    router.push(
      query.trim()
        ? `/restaurants?search=${encodeURIComponent(query.trim())}`
        : "/restaurants"
    );
  }

  return (
    <section
      ref={heroRef}
      className="relative min-h-screen overflow-hidden"
    >
      {/* ── Background layers ── */}
      <div className="absolute inset-0 bg-obsidian-950" />

      {/* Parallax radial bloom */}
      <motion.div
        style={{
          y,
          background:
            "radial-gradient(ellipse 80% 60% at 50% 40%, rgba(245,158,11,0.09) 0%, transparent 70%)",
        }}
        className="absolute inset-0 pointer-events-none"
      />

      {/* Breathing orb */}
      <motion.div
        animate={{ scale: [1, 1.12, 1], opacity: [0.08, 0.16, 0.08] }}
        transition={{ duration: 9, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[900px] h-[900px] rounded-full pointer-events-none"
        style={{
          background:
            "radial-gradient(circle, rgba(245,158,11,0.14) 0%, transparent 65%)",
          filter: "blur(48px)",
        }}
      />

      {/* Grid texture */}
      <div
        className="absolute inset-0 opacity-[0.025] pointer-events-none"
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.4) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.4) 1px,transparent 1px)",
          backgroundSize: "80px 80px",
        }}
      />

      {/* ── Main content — pt-20 clears the 64px fixed navbar ── */}
      <motion.div
        style={{ opacity }}
        className="relative z-10 flex flex-col items-center text-center px-6 pt-32 pb-24 max-w-4xl mx-auto"
      >
        {/* Eyebrow pill */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass-gold text-gold-400 text-[11px] font-semibold tracking-[0.14em] uppercase mb-10"
        >
          <span className="w-1.5 h-1.5 rounded-full bg-gold-400 animate-pulse" />
          Premium Food Delivery in Nairobi
        </motion.div>

        {/* Headline */}
        <motion.h1
          initial={{ opacity: 0, y: 28 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.65, delay: 0.08 }}
          className="font-display font-black leading-[0.95] tracking-tight mb-6"
          style={{ fontSize: "clamp(3.5rem, 10vw, 7rem)" }}
        >
          Culinary
          <br />
          <span className="relative inline-block">
            <AnimatePresence mode="wait">
              <motion.span
                key={wordIdx}
                initial={{ opacity: 0, y: 20, filter: "blur(6px)" }}
                animate={{ opacity: 1, y: 0,  filter: "blur(0px)" }}
                exit={{   opacity: 0, y: -20, filter: "blur(6px)" }}
                transition={{ duration: 0.45, ease: [0.19, 1, 0.22, 1] }}
                className="text-gradient-gold inline-block"
              >
                {HERO_WORDS[wordIdx]}
              </motion.span>
            </AnimatePresence>
            {/* Underline accent */}
            <motion.span
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ duration: 0.9, delay: 0.5 }}
              className="absolute -bottom-2 left-0 right-0 h-px bg-gradient-to-r from-transparent via-gold-400 to-transparent origin-left rounded-full"
            />
          </span>
          <br />
          Delivered
        </motion.h1>

        {/* Subtitle */}
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.2 }}
          className="text-white/50 text-lg sm:text-xl max-w-md mx-auto leading-relaxed mb-10"
        >
          Nairobi&apos;s finest restaurants. Extraordinary flavours. Delivered with
          precision to your door.
        </motion.p>

        {/* Search bar */}
        <motion.form
          initial={{ opacity: 0, y: 20, scale: 0.97 }}
          animate={{ opacity: 1, y: 0,  scale: 1 }}
          transition={{ duration: 0.55, delay: 0.3 }}
          onSubmit={handleSearch}
          className="w-full max-w-lg mx-auto mb-10"
        >
          <div className="relative glass rounded-2xl border border-white/[0.08] hover:border-gold-500/25 transition-colors duration-300 shadow-[0_8px_40px_rgba(0,0,0,0.5)]">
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
        </motion.form>

        {/* CTA row */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.42 }}
          className="flex items-center justify-center gap-3 flex-wrap mb-8"
        >
          <Link href="/restaurants" className="btn-gold">
            Browse Restaurants
          </Link>
          <Link href="/auth/register" className="btn-ghost">
            Create Account
          </Link>
        </motion.div>

        {/* Social proof chips — inline, centered, no absolute positioning */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.58 }}
          className="flex items-center justify-center gap-3 flex-wrap"
        >
          {[
            { icon: Star,  text: "4.9 ★ Rated" },
            { icon: Flame, text: "Trending Now" },
            { icon: Clock, text: "30 min avg" },
          ].map(({ icon: Icon, text }) => (
            <span
              key={text}
              className="inline-flex items-center gap-1.5 glass-gold rounded-full px-3 py-1.5 text-[11px] font-semibold text-gold-400 tracking-wide"
            >
              <Icon size={11} />
              {text}
            </span>
          ))}
        </motion.div>
      </motion.div>

      {/* Scroll indicator — pinned to bottom of section */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.4 }}
        className="absolute bottom-6 left-1/2 -translate-x-1/2 flex flex-col items-center gap-1 text-white/25"
      >
        <span className="text-[9px] tracking-[0.2em] uppercase">Scroll</span>
        <motion.div
          animate={{ y: [0, 5, 0] }}
          transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
        >
          <ChevronDown size={14} />
        </motion.div>
      </motion.div>
    </section>
  );
}
