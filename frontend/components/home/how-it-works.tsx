"use client";

import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { Search, ShoppingCart, Truck, CheckCircle } from "lucide-react";

const STEPS = [
  {
    icon: Search,
    title: "Discover",
    description:
      "Browse Nairobi's finest restaurants. Filter by cuisine, rating, or delivery time.",
    number: "01",
  },
  {
    icon: ShoppingCart,
    title: "Order",
    description:
      "Add your favourites to cart. Customise, choose delivery address, and checkout securely.",
    number: "02",
  },
  {
    icon: Truck,
    title: "Track",
    description:
      "Watch your order in real-time — from kitchen confirmation to your doorstep.",
    number: "03",
  },
  {
    icon: CheckCircle,
    title: "Enjoy",
    description:
      "Savour restaurant-quality food in the comfort of your home. Leave a review.",
    number: "04",
  },
];

export function HowItWorks() {
  const ref    = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <section ref={ref} className="py-24 px-6 relative overflow-hidden">
      {/* BG accent */}
      <div
        className="absolute inset-0 opacity-30 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 60% 40% at 50% 50%, rgba(245,158,11,0.06) 0%, transparent 70%)",
        }}
      />

      <div className="max-w-5xl mx-auto relative">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5 }}
          className="text-center mb-16"
        >
          <p className="text-gold-500 text-xs font-semibold tracking-widest uppercase mb-2">
            Simple & seamless
          </p>
          <h2 className="font-display font-bold text-4xl sm:text-5xl">
            How It Works
          </h2>
        </motion.div>

        {/* Steps */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 relative">
          {/* Connecting line (desktop) */}
          <div className="hidden lg:block absolute top-8 left-[12.5%] right-[12.5%] h-px bg-gradient-to-r from-transparent via-gold-500/30 to-transparent pointer-events-none" />

          {STEPS.map((step, i) => (
            <motion.div
              key={step.number}
              initial={{ opacity: 0, y: 32 }}
              animate={inView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, delay: i * 0.12 }}
              className="card-glass p-6 text-center relative"
            >
              {/* Number */}
              <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                <span
                  className="font-display font-black text-[11px] tracking-widest text-gold-500/60 px-2 py-0.5 glass rounded-full border border-gold-500/20"
                >
                  {step.number}
                </span>
              </div>

              {/* Icon */}
              <div className="w-16 h-16 rounded-2xl glass-gold flex items-center justify-center mx-auto mb-4 mt-2">
                <step.icon size={24} className="text-gold-400" />
              </div>

              <h3 className="font-display font-semibold text-lg mb-2">{step.title}</h3>
              <p className="text-white/40 text-sm leading-relaxed">{step.description}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
