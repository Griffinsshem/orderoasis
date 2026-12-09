"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import Image from "next/image";
import { Star, Clock, ArrowRight, Truck } from "lucide-react";
import { get } from "@/lib/api";
import { formatPrice } from "@/lib/utils";
import type { Restaurant, PaginatedResponse } from "@/lib/types";

function RestaurantCard({ r }: { r: Restaurant }) {
  return (
    <Link href={`/restaurants/${r.slug}`} className="group block">
      <div className="card-glass overflow-hidden rounded-2xl">
        {/* Cover image */}
        <div className="relative h-48 overflow-hidden bg-obsidian-800">
          {r.cover_url ? (
            <Image
              src={r.cover_url}
              alt={r.name}
              fill
              className="object-cover"
              sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
            />
          ) : (
            <div className="absolute inset-0 flex items-center justify-center">
              <span className="text-6xl opacity-20">🍽</span>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-obsidian-900/80 to-transparent" />

          {r.logo_url && (
            <div className="absolute bottom-3 left-3 w-10 h-10 rounded-xl overflow-hidden border-2 border-white/20">
              <Image src={r.logo_url} alt="" fill className="object-cover" sizes="40px" />
            </div>
          )}
        </div>

        {/* Body */}
        <div className="p-4">
          <div className="flex items-start justify-between gap-3">
            <h3 className="font-display font-semibold text-lg leading-tight group-hover:text-gold-400 transition-colors duration-200">
              {r.name}
            </h3>
            {r.rating != null && (
              <span className="flex items-center gap-1 text-sm font-semibold shrink-0">
                <Star size={12} className="text-gold-400 fill-gold-400" />
                {r.rating.toFixed(1)}
              </span>
            )}
          </div>

          {r.cuisine_type && (
            <p className="text-gold-500/80 text-[11px] font-semibold tracking-wider uppercase mt-1">
              {r.cuisine_type}
            </p>
          )}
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
            <div className="ml-auto text-xs text-white/50">
              Min {formatPrice(r.min_order)}
            </div>
          </div>
        </div>
      </div>
    </Link>
  );
}

export function FeaturedRestaurants() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["restaurants", "featured"],
    queryFn: () => get<PaginatedResponse<Restaurant>>("/restaurants?per_page=6"),
  });

  const restaurants = data?.items ?? [];

  return (
    <section className="py-24 px-6">
      <div className="max-w-6xl mx-auto">
        {/* Section header */}
        <div className="flex items-end justify-between mb-12">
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
            className="hidden sm:flex items-center gap-2 text-sm text-white/50 hover:text-gold-400 transition-colors duration-200"
          >
            View all
            <ArrowRight size={14} />
          </Link>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="card-glass rounded-2xl h-72 animate-pulse" />
            ))}
          </div>
        ) : isError ? (
          <div className="text-center py-16 space-y-4">
            <p className="text-white/50">We couldn&apos;t load restaurants right now.</p>
            <button onClick={() => refetch()} className="btn-ghost">Try again</button>
          </div>
        ) : restaurants.length === 0 ? (
          <p className="text-white/40 text-center py-16">
            No restaurants available yet. Check back soon!
          </p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {restaurants.map((r) => (
              <RestaurantCard key={r.id} r={r} />
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
