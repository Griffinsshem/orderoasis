"use client";

import { useState, useEffect, useRef } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { Search, SlidersHorizontal, X, ChevronDown, Star, Clock, Bike } from "lucide-react";
import { get } from "@/lib/api";
import type { Restaurant, PaginatedResponse } from "@/lib/types";
import { formatPrice, cn } from "@/lib/utils";
import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";

/* ─── Skeleton ─────────────────────────────────────────────── */
function RestaurantCardSkeleton() {
  return (
    <div className="card-glass overflow-hidden animate-pulse">
      <div className="h-48 bg-white/5" />
      <div className="p-4 space-y-3">
        <div className="h-4 bg-white/5 rounded w-2/3" />
        <div className="h-3 bg-white/5 rounded w-1/2" />
        <div className="flex gap-3">
          <div className="h-3 bg-white/5 rounded w-12" />
          <div className="h-3 bg-white/5 rounded w-16" />
        </div>
      </div>
    </div>
  );
}

/* ─── Restaurant Card ───────────────────────────────────────── */
function RestaurantCard({ r, index }: { r: Restaurant; index: number }) {
  const router = useRouter();

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay: index * 0.06 }}
      onClick={() => router.push(`/restaurants/${r.slug}`)}
      className="card-glass overflow-hidden cursor-pointer group"
    >
      {/* Cover */}
      <div className="relative h-48 bg-obsidian-800 overflow-hidden">
        {r.cover_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={r.cover_url}
            alt={r.name}
            className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <span className="text-5xl opacity-30">🍽️</span>
          </div>
        )}
        {/* Gradient overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-obsidian-950/80 via-transparent to-transparent" />

        {/* Cuisine badge */}
        {r.cuisine_type && (
          <span className="absolute top-3 left-3 px-2 py-0.5 glass text-gold-400 text-[11px] font-semibold tracking-wider uppercase rounded-full border border-gold-500/20">
            {r.cuisine_type}
          </span>
        )}

        {/* Rating */}
        {r.rating != null && (
          <div className="absolute top-3 right-3 flex items-center gap-1 px-2 py-0.5 glass rounded-full">
            <Star size={10} className="text-gold-400 fill-gold-400" />
            <span className="text-xs font-semibold text-white">{r.rating.toFixed(1)}</span>
          </div>
        )}
      </div>

      {/* Body */}
      <div className="p-4">
        <h3 className="font-display font-semibold text-base mb-1 group-hover:text-gold-400 transition-colors line-clamp-1">
          {r.name}
        </h3>
        {r.description && (
          <p className="text-white/40 text-xs leading-relaxed line-clamp-2 mb-3">
            {r.description}
          </p>
        )}
        <div className="flex items-center gap-4 text-white/40 text-xs">
          <span className="flex items-center gap-1">
            <Bike size={11} className="text-gold-500/50" />
            {r.delivery_fee != null ? formatPrice(r.delivery_fee) : "Free"} delivery
          </span>
          {r.avg_delivery_minutes && (
            <span className="flex items-center gap-1">
              <Clock size={11} className="text-gold-500/50" />
              {r.avg_delivery_minutes} min
            </span>
          )}
        </div>
      </div>
    </motion.div>
  );
}

/* ─── CUISINES ──────────────────────────────────────────────── */
const CUISINES = [
  "All", "Kenyan", "Indian", "Chinese", "Italian", "American",
  "Japanese", "Mexican", "Mediterranean", "Ethiopian", "Fast Food",
];

/* ─── Page ──────────────────────────────────────────────────── */
export default function RestaurantsPage() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const [search, setSearch]     = useState(searchParams.get("search") ?? "");
  const [cuisine, setCuisine]   = useState("All");
  const [sort, setSort]         = useState(searchParams.get("sort") ?? "popular");
  const [page, setPage]         = useState(1);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  /* Debounced search query string */
  const [debouncedSearch, setDebouncedSearch] = useState(search);
  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 400);
    return () => clearTimeout(t);
  }, [search]);

  /* Reset page when filters change */
  useEffect(() => { setPage(1); }, [debouncedSearch, cuisine, sort]);

  const { data, isLoading, isError } = useQuery<PaginatedResponse<Restaurant>>({
    queryKey: ["restaurants", debouncedSearch, cuisine, sort, page],
    queryFn: () =>
      get<PaginatedResponse<Restaurant>>("/restaurants", {
        search: debouncedSearch || undefined,
        cuisine_type: cuisine === "All" ? undefined : cuisine,
        sort,
        page,
        per_page: 12,
      }),
    staleTime: 60_000,
  });

  const restaurants = data?.items ?? [];
  const totalPages  = data ? Math.ceil(data.total / data.per_page) : 1;

  return (
    <>
      <Navbar />
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        {/* Hero band */}
        <section className="px-6 py-12 text-center relative overflow-hidden">
          <div
            className="absolute inset-0 opacity-20 pointer-events-none"
            style={{ background: "radial-gradient(ellipse 60% 50% at 50% 0%, rgba(245,158,11,0.15) 0%, transparent 70%)" }}
          />
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="font-display font-bold text-4xl sm:text-5xl mb-3"
          >
            Explore <span className="text-gradient-gold">Restaurants</span>
          </motion.h1>
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="text-white/40 text-sm max-w-sm mx-auto mb-8"
          >
            From local favourites to hidden gems — Nairobi&rsquo;s best on one platform.
          </motion.p>

          {/* Search bar */}
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}
            className="max-w-xl mx-auto relative"
          >
            <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-white/30 pointer-events-none" />
            <input
              ref={inputRef}
              type="text"
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search restaurant or cuisine…"
              className="w-full bg-white/5 border border-white/10 rounded-xl pl-10 pr-10 py-3 text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold-500/50 focus:bg-white/8 transition-all"
            />
            {search && (
              <button
                onClick={() => { setSearch(""); inputRef.current?.focus(); }}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-white/30 hover:text-white/70 transition-colors"
              >
                <X size={14} />
              </button>
            )}
          </motion.div>
        </section>

        {/* Filters */}
        <section className="max-w-7xl mx-auto px-6 mb-8">
          <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
            {/* Cuisine pills */}
            <div className="flex gap-2 flex-wrap">
              {CUISINES.map(c => (
                <button
                  key={c}
                  onClick={() => setCuisine(c)}
                  className={cn(
                    "px-3 py-1 rounded-full text-xs font-medium transition-all",
                    cuisine === c
                      ? "bg-gold-500 text-obsidian-950"
                      : "glass text-white/50 hover:text-white/80 border border-white/10"
                  )}
                >
                  {c}
                </button>
              ))}
            </div>

            {/* Sort dropdown */}
            <div className="relative shrink-0">
              <button
                onClick={() => setFiltersOpen(o => !o)}
                className="flex items-center gap-2 glass border border-white/10 px-3 py-1.5 rounded-lg text-xs text-white/60 hover:text-white/90 transition-colors"
              >
                <SlidersHorizontal size={12} />
                Sort
                <ChevronDown size={12} className={cn("transition-transform", filtersOpen && "rotate-180")} />
              </button>

              <AnimatePresence>
                {filtersOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 6, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 6, scale: 0.97 }}
                    className="absolute right-0 mt-2 w-44 card-glass rounded-xl overflow-hidden z-10"
                  >
                    {[
                      { label: "Most Popular", value: "popular" },
                      { label: "Highest Rated", value: "rating" },
                      { label: "Newest", value: "newest" },
                      { label: "Fastest Delivery", value: "delivery_time" },
                    ].map(({ label, value }) => (
                      <button
                        key={value}
                        onClick={() => { setSort(value); setFiltersOpen(false); }}
                        className={cn(
                          "w-full text-left px-4 py-2.5 text-xs transition-colors",
                          sort === value
                            ? "text-gold-400 bg-gold-500/10"
                            : "text-white/50 hover:text-white/90 hover:bg-white/5"
                        )}
                      >
                        {label}
                      </button>
                    ))}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </section>

        {/* Grid */}
        <section className="max-w-7xl mx-auto px-6">
          {isError && (
            <div className="text-center py-20 text-white/40">
              <p className="text-4xl mb-3">⚠️</p>
              <p>Could not load restaurants. Please try again.</p>
            </div>
          )}

          {!isError && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
              {isLoading
                ? Array.from({ length: 12 }).map((_, i) => <RestaurantCardSkeleton key={i} />)
                : restaurants.length === 0
                  ? (
                    <div className="col-span-full text-center py-24 text-white/30">
                      <p className="text-5xl mb-4">🍽️</p>
                      <p className="font-display text-lg">No restaurants found</p>
                      <p className="text-sm mt-1">Try a different search or cuisine</p>
                    </div>
                  )
                  : restaurants.map((r, i) => <RestaurantCard key={r.id} r={r} index={i} />)
              }
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex justify-center gap-2 mt-12">
              {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
                <button
                  key={p}
                  onClick={() => setPage(p)}
                  className={cn(
                    "w-9 h-9 rounded-lg text-sm font-medium transition-all",
                    p === page
                      ? "bg-gold-500 text-obsidian-950"
                      : "glass border border-white/10 text-white/50 hover:text-white/80"
                  )}
                >
                  {p}
                </button>
              ))}
            </div>
          )}
        </section>
      </main>
      <Footer />
    </>
  );
}
