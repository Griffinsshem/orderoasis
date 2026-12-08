"use client";

import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { Search, ShoppingCart, Truck, CheckCircle } from "lucide-react";
import Link from "next/link";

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
    <section ref={ref} className="py-28 px-6 relative overflow-hidden">
      {/* Background radial */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse 60% 50% at 50% 50%, rgba(245,158,11,0.05) 0%, transparent 70%)",
        }}
      />

      <div className="max-w-5xl mx-auto relative">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.55 }}
          className="text-center mb-20"
        >
          <p className="text-gold-500 text-[11px] font-semibold tracking-[0.18em] uppercase mb-3">
            Simple &amp; Seamless
          </p>
          <h2 className="font-display font-bold text-4xl sm:text-5xl mb-4">
            How It Works
          </h2>
          <p className="text-white/40 text-base max-w-sm mx-auto">
            From discovery to your doorstep in four effortless steps.
          </p>
        </motion.div>

        {/* Steps grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 relative">
          {/* Connecting line (desktop only) */}
          <div className="hidden lg:block absolute top-9 left-[12.5%] right-[12.5%] h-px bg-gradient-to-r from-transparent via-gold-500/25 to-transparent pointer-events-none" />

          {STEPS.map((step, i) => (
            <motion.div
              key={step.number}
              initial={{ opacity: 0, y: 28 }}
              animate={inView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.5, delay: i * 0.1, ease: [0.19, 1, 0.22, 1] }}
              className="card-glass p-7 text-center relative group"
            >
              {/* Step number chip */}
              <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                <span className="font-mono text-[10px] font-bold tracking-widest text-gold-500/70 px-2.5 py-0.5 glass rounded-full border border-gold-500/15">
                  {step.number}
                </span>
              </div>

              {/* Icon */}
              <div className="w-14 h-14 rounded-2xl glass-gold flex items-center justify-center mx-auto mb-5 mt-2 transition-transform duration-300 group-hover:scale-110">
                <step.icon size={22} className="text-gold-400" />
              </div>

              <h3 className="font-display font-semibold text-lg mb-2">
                {step.title}
              </h3>
              <p className="text-white/40 text-sm leading-relaxed">
                {step.description}
              </p>
            </motion.div>
          ))}
        </div>

        {/* Bottom CTA */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={inView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5, delay: 0.5 }}
          className="text-center mt-14"
        >
          <Link href="/restaurants" className="btn-gold">
            Get Started — It's Free
          </Link>
        </motion.div>
      </div>
    </section>
  );
}
