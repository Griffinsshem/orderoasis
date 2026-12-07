"use client";

import { useRef } from "react";
import { motion, useInView } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import Image from "next/image";
import { Star, Clock, ArrowRight, Truck } from "lucide-react";
import { get } from "@/lib/api";
import { formatPrice } from "@/lib/utils";
import type { Restaurant, PaginatedResponse } from "@/lib/types";

function RestaurantCard({ r, index }: { r: Restaurant; index: number }) {
  const ref    = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 32 }}
      animate={inView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.55, delay: index * 0.08, ease: [0.19, 1, 0.22, 1] }}
    >
      <Link href={`/restaurants/${r.slug}`} className="group block">
        <div className="card-glass overflow-hidden rounded-2xl">
          {/* Cover image */}
          <div className="relative h-48 overflow-hidden bg-obsidian-800">
            {r.cover_url ? (
              <Image
                src={r.cover_url}
                alt={r.name}
                fill
                className="object-cover transition-transform duration-700 group-hover:scale-105"
                sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
              />
            ) : (
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="text-6xl opacity-20">🍽</span>
              </div>
            )}
            {/* Gradient overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-obsidian-900/80 to-transparent" />

            {/* Cuisine badge */}
            <div className="absolute top-3 left-3">
              <span className="glass-gold rounded-full px-2.5 py-1 text-[10px] font-semibold text-gold-400 uppercase tracking-wider">
                {r.cuisine_type}
              </span>
            </div>

            {/* Rating */}
            <div className="absolute top-3 right-3 flex items-center gap-1 glass rounded-full px-2.5 py-1">
              <Star size={11} className="text-gold-400 fill-gold-400" />
              <span className="text-xs font-semibold">{r.rating.toFixed(1)}</span>
            </div>

            {/* Logo overlay */}
            {r.logo_url && (
              <div className="absolute bottom-3 left-3 w-10 h-10 rounded-xl overflow-hidden border-2 border-white/20">
                <Image src={r.logo_url} alt="" fill className="object-cover" sizes="40px" />
              </div>
            )}
          </div>

          {/* Body */}
          <div className="p-4">
            <h3 className="font-display font-semibold text-lg leading-tight group-hover:text-gold-400 transition-colors duration-200">
              {r.name}
            </h3>
            <p className="text-white/40 text-xs mt-1 line-clamp-1">{r.address}</p>

            <div className="flex items-center gap-3 mt-3">
              <div className="flex items-center gap-1 text-xs text-white/50">
                <Clock size={12} className="text-white/30" />
                {r.avg_delivery_minutes} min
              </div>
              <div className="flex items-center gap-1 text-xs text-white/50">
                <Truck size={12} className="text-white/30" />
                {r.delivery_fee === 0
                  ? "Free delivery"
                  : `${formatPrice(r.delivery_fee)} delivery`}
              </div>
              <div className="ml-auto flex items-center gap-1 text-xs text-white/50">
                Min {formatPrice(r.min_order)}
              </div>
            </div>
          </div>
        </div>
      </Link>
    </motion.div>
  );
}

export function FeaturedRestaurants() {
  const sectionRef = useRef<HTMLDivElement>(null);
  const headerInView = useInView(sectionRef, { once: true, margin: "-60px" });

  const { data, isLoading } = useQuery({
    queryKey: ["restaurants", "featured"],
    queryFn: () => get<PaginatedResponse<Restaurant>>("/restaurants?per_page=6"),
  });

  const restaurants = data?.items ?? [];

  return (
    <section ref={sectionRef} className="py-24 px-6">
      <div className="max-w-6xl mx-auto">
        {/* Section header */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={headerInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.5 }}
          className="flex items-end justify-between mb-12"
        >
          <div>
            <p className="text-gold-500 text-xs font-semibold tracking-widest uppercase mb-2">
              Curated for you
            </p>
            <h2 className="font-display font-bold text-4xl sm:text-5xl">
              Featured <span className="text-gradient-gold">Restaurants</span>
            </h2>
          </div>
          <Link
            href="/restaurants"
            className="hidden sm:flex items-center gap-2 text-sm text-white/50 hover:text-gold-400 transition-colors duration-200 group"
          >
            View all
            <ArrowRight size={14} className="group-hover:translate-x-1 transition-transform" />
          </Link>
        </motion.div>

        {/* Grid */}
        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div
                key={i}
                className="card-glass rounded-2xl h-72 animate-pulse"
              />
            ))}
          </div>
        ) : restaurants.length === 0 ? (
          <p className="text-white/40 text-center py-16">
            No restaurants available yet. Check back soon!
          </p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {restaurants.map((r, i) => (
              <RestaurantCard key={r.id} r={r} index={i} />
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
