"use client";

import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { UtensilsCrossed, Users, Clock, MapPin } from "lucide-react";

const STATS = [
  { icon: UtensilsCrossed, value: "200+",   label: "Partner Restaurants",     suffix: "" },
  { icon: Users,           value: "50K+",   label: "Happy Customers",          suffix: "" },
  { icon: Clock,           value: "28",     label: "Min Avg Delivery",         suffix: " min" },
  { icon: MapPin,          value: "15",     label: "Nairobi Neighbourhoods",   suffix: "" },
];

export function StatsBar() {
  const ref    = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <section
      ref={ref}
      className="relative py-16 overflow-hidden"
    >
      {/* Top & bottom separator lines */}
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-gold-500/20 to-transparent" />
      <div className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-gold-500/20 to-transparent" />

      {/* Subtle gold tint */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 70% 100% at 50% 50%, rgba(245,158,11,0.04) 0%, transparent 70%)",
        }}
      />

      <div className="relative max-w-5xl mx-auto px-6 grid grid-cols-2 lg:grid-cols-4 gap-8 lg:gap-12">
        {STATS.map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 20 }}
            animate={inView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.5, delay: i * 0.1, ease: [0.19, 1, 0.22, 1] }}
            className="flex flex-col items-center text-center gap-4"
          >
            {/* Icon ring */}
            <div className="w-11 h-11 rounded-2xl glass-gold flex items-center justify-center shrink-0">
              <stat.icon size={18} className="text-gold-400" />
            </div>

            {/* Number */}
            <div>
              <p className="font-display font-black text-3xl sm:text-4xl text-white leading-none">
                {stat.value}
                {stat.suffix && (
                  <span className="text-xl text-gold-400 ml-0.5">{stat.suffix}</span>
                )}
              </p>
              <p className="text-white/35 text-xs font-medium mt-1.5 tracking-wide">
                {stat.label}
              </p>
            </div>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
