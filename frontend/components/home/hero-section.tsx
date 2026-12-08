"use client";

import { useRef, useEffect, useState } from "react";
import { motion, useScroll, useTransform, AnimatePresence } from "framer-motion";
import Link from "next/link";
import { Search, ChevronDown, Flame, Clock, Star } from "lucide-react";
import { useRouter } from "next/navigation";

const HERO_WORDS = ["Excellence", "Luxury", "Perfection", "Artistry"];

const FLOATING_BADGES = [
  { icon: Star,  text: "4.9 ★ Rated",       delay: 0,   x: "left-[8%]",  y: "top-[38%]"  },
  { icon: Flame, text: "Trending Now",        delay: 0.2, x: "right-[8%]", y: "top-[32%]"  },
  { icon: Clock, text: "30 min avg delivery", delay: 0.4, x: "left-[8%]",  y: "top-[62%]"  },
];

export function HeroSection() {
  const router            = useRouter();
  const heroRef           = useRef<HTMLDivElement>(null);
  const [wordIdx, setWordIdx] = useState(0);
  const [query,   setQuery]   = useState("");

  const { scrollYProgress } = useScroll({ target: heroRef, offset: ["start start", "end start"] });
  const y       = useTransform(scrollYProgress, [0, 1], ["0%", "30%"]);
  const opacity = useTransform(scrollYProgress, [0, 0.6], [1, 0]);

  /* Cycling headline word */
  useEffect(() => {
    const id = setInterval(() => setWordIdx((i) => (i + 1) % HERO_WORDS.length), 2800);
    return () => clearInterval(id);
  }, []);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (query.trim()) {
      router.push(`/restaurants?search=${encodeURIComponent(query.trim())}`);
    } else {
      router.push("/restaurants");
    }
  }

  return (
    <section
      ref={heroRef}
      className="relative min-h-screen flex items-center justify-center overflow-hidden"
    >
      {/* ---- Cinematic background layers ---- */}

      {/* Deep gradient base */}
      <div className="absolute inset-0 bg-obsidian-950" />

      {/* Radial gold bloom */}
      <motion.div
        style={{ y }}
        className="absolute inset-0 bg-hero-radial pointer-events-none"
      />

      {/* Animated orbs */}
      <motion.div
        animate={{ scale: [1, 1.15, 1], opacity: [0.12, 0.2, 0.12] }}
        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[800px] h-[800px] rounded-full"
        style={{
          background: "radial-gradient(circle, rgba(245,158,11,0.12) 0%, transparent 70%)",
          filter: "blur(40px)",
        }}
      />
      <motion.div
        animate={{ scale: [1.1, 1, 1.1], opacity: [0.06, 0.12, 0.06] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut", delay: 2 }}
        className="absolute bottom-0 left-1/4 w-[600px] h-[600px] rounded-full"
        style={{
          background: "radial-gradient(circle, rgba(217,119,6,0.1) 0%, transparent 70%)",
          filter: "blur(60px)",
        }}
      />

      {/* Grid texture */}
      <div
        className="absolute inset-0 opacity-[0.03] pointer-events-none"
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.3) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.3) 1px, transparent 1px)",
          backgroundSize: "80px 80px",
        }}
      />

      {/* Floating badges — anchored to the section edges (desktop only) */}
      <div className="hidden lg:block">
        {FLOATING_BADGES.map((badge, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.6 + badge.delay, duration: 0.5 }}
            style={{ animationDelay: `${i * 2}s` }}
            className={`absolute ${badge.x} ${badge.y} glass-gold rounded-xl px-3 py-2 flex items-center gap-2 text-xs font-semibold text-gold-400 animate-float`}
          >
            <badge.icon size={12} />
            {badge.text}
          </motion.div>
        ))}
      </div>

      {/* ---- Main content ---- */}
      <motion.div
        style={{ opacity }}
        className="relative z-10 max-w-5xl mx-auto px-6 text-center"
      >
        {/* Eyebrow pill */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass-gold text-gold-400 text-xs font-semibold tracking-widest uppercase mb-8"
        >
          <span className="w-1.5 h-1.5 rounded-full bg-gold-400 animate-pulse" />
          Premium Food Delivery in Nairobi
        </motion.div>

        {/* Headline */}
        <motion.h1
          initial={{ opacity: 0, y: 32 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.1 }}
          className="font-display font-black text-6xl sm:text-7xl lg:text-8xl leading-none mb-6"
        >
          Culinary
          <br />
          <span className="relative inline-block">
            <AnimatePresence mode="wait">
              <motion.span
                key={wordIdx}
                initial={{ opacity: 0, y: 24, filter: "blur(8px)" }}
                animate={{ opacity: 1, y: 0,  filter: "blur(0px)" }}
                exit={{   opacity: 0, y: -24, filter: "blur(8px)" }}
                transition={{ duration: 0.5, ease: [0.19, 1, 0.22, 1] }}
                className="text-gradient-gold inline-block"
              >
                {HERO_WORDS[wordIdx]}
              </motion.span>
            </AnimatePresence>
            {/* Underline accent */}
            <motion.span
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ duration: 0.8, delay: 0.6 }}
              className="absolute -bottom-2 left-0 right-0 h-0.5 bg-gold-shimmer origin-left rounded-full"
            />
          </span>
          <br />
          Delivered
        </motion.h1>

        {/* Subtitle */}
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.25 }}
          className="text-white/50 text-lg sm:text-xl max-w-xl mx-auto leading-relaxed mb-10"
        >
          Nairobi's finest restaurants. Extraordinary flavors. Delivered with precision
          to your door.
        </motion.p>

        {/* Search bar */}
        <motion.form
          initial={{ opacity: 0, y: 24, scale: 0.98 }}
          animate={{ opacity: 1, y: 0,  scale: 1 }}
          transition={{ duration: 0.6, delay: 0.35 }}
          onSubmit={handleSearch}
          className="relative max-w-xl mx-auto mb-8"
        >
          <div className="relative glass rounded-2xl border border-white/[0.1] hover:border-gold-500/30 transition-colors duration-300 shadow-[0_8px_32px_rgba(0,0,0,0.4)]">
            <Search
              className="absolute left-4 top-1/2 -translate-y-1/2 text-white/30"
              size={18}
            />
            <input
              type="text"
              placeholder="Search restaurants or cuisines…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="w-full bg-transparent pl-11 pr-32 py-4 text-white placeholder:text-white/30 outline-none text-sm font-medium"
            />
            <button
              type="submit"
              className="absolute right-2 top-1/2 -translate-y-1/2 btn-gold text-sm px-5 py-2.5"
            >
              Search
            </button>
          </div>
        </motion.form>

        {/* CTA row */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.45 }}
          className="flex items-center justify-center gap-4 flex-wrap"
        >
          <Link href="/restaurants" className="btn-gold">
            Browse Restaurants
          </Link>
          <Link href="/auth/register" className="btn-ghost">
            Create Account
          </Link>
        </motion.div>
      </motion.div>

      {/* Scroll indicator */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.2 }}
        className="absolute bottom-8 left-1/2 -translate-x-1/2 flex flex-col items-center gap-1 text-white/30"
      >
        <span className="text-[10px] tracking-widest uppercase">Scroll</span>
        <motion.div
          animate={{ y: [0, 6, 0] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: "easeInOut" }}
        >
          <ChevronDown size={16} />
        </motion.div>
      </motion.div>
    </section>
  );
}
