"use client";

import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { UtensilsCrossed, Users, Clock, MapPin } from "lucide-react";

const STATS = [
  { icon: UtensilsCrossed, value: "200+",   label: "Partner Restaurants" },
  { icon: Users,           value: "50K+",   label: "Happy Customers"     },
  { icon: Clock,           value: "28 min", label: "Average Delivery"    },
  { icon: MapPin,          value: "15",     label: "Nairobi Neighbourhoods" },
];

export function StatsBar() {
  const ref    = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <section
      ref={ref}
      className="relative py-16 overflow-hidden"
      style={{
        background: "linear-gradient(to right, rgba(245,158,11,0.04), rgba(245,158,11,0.08), rgba(245,158,11,0.04))",
        borderTop:    "1px solid rgba(245,158,11,0.12)",
        borderBottom: "1px solid rgba(245,158,11,0.12)",
      }}
    >
      <div className="max-w-5xl mx-auto px-6 grid grid-cols-2 lg:grid-cols-4 gap-8">
        {STATS.map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 24 }}
            animate={inView ? { opacity: 1, y: 0 } : {}}
            transition={{ duration: 0.5, delay: i * 0.1 }}
            className="flex flex-col items-center text-center gap-3"
          >
            <div className="w-12 h-12 rounded-2xl glass-gold flex items-center justify-center">
              <stat.icon size={20} className="text-gold-400" />
            </div>
            <div>
              <p className="font-display font-bold text-3xl text-white">{stat.value}</p>
              <p className="text-white/40 text-sm mt-0.5">{stat.label}</p>
            </div>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
