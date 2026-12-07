"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, Star, Clock, Bike, Plus, ShoppingCart } from "lucide-react";
import { get } from "@/lib/api";
import type { Restaurant, MenuItem } from "@/lib/types";
import { formatPrice, cn } from "@/lib/utils";
import { useCart } from "@/store/cart";
import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";
import toast from "react-hot-toast";

/* ─── Menu item card ────────────────────────────────────────── */
function MenuItemCard({ item, restaurantId, restaurantName }: { item: MenuItem; restaurantId: string; restaurantName: string }) {
  const addItem  = useCart(s => s.addItem);
  const openCart = useCart(s => s.openCart);

  const handleAdd = () => {
    addItem(item, restaurantId, restaurantName);
    toast.success(`${item.name} added`);
    openCart();
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        "card-glass p-4 flex gap-4 items-start",
        !item.is_available && "opacity-40 pointer-events-none"
      )}
    >
      {/* Image */}
      {item.image_url && (
        <div className="w-20 h-20 rounded-xl overflow-hidden shrink-0 bg-obsidian-800">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={item.image_url} alt={item.name} className="w-full h-full object-cover" />
        </div>
      )}

      {/* Text */}
      <div className="flex-1 min-w-0">
        <h4 className="font-semibold text-sm mb-0.5 line-clamp-1">{item.name}</h4>
        {item.description && (
          <p className="text-white/40 text-xs line-clamp-2 leading-relaxed mb-2">{item.description}</p>
        )}
        <p className="text-gold-400 font-semibold text-sm">{formatPrice(item.price)}</p>
        {!item.is_available && (
          <p className="text-white/30 text-xs mt-1">Currently unavailable</p>
        )}
      </div>

      {/* Add button */}
      {item.is_available && (
        <button
          onClick={handleAdd}
          className="shrink-0 w-8 h-8 rounded-lg glass-gold flex items-center justify-center hover:bg-gold-500/30 transition-colors"
        >
          <Plus size={14} className="text-gold-400" />
        </button>
      )}
    </motion.div>
  );
}

/* ─── Page ──────────────────────────────────────────────────── */
interface RestaurantDetail extends Restaurant {
  menu_items: MenuItem[];
}

export default function RestaurantDetailPage() {
  const { slug }  = useParams<{ slug: string }>();
  const router    = useRouter();
  const [cat, setCat] = useState<string | null>(null);

  const { data: restaurant, isLoading, isError } = useQuery<RestaurantDetail>({
    queryKey: ["restaurant", slug],
    queryFn:  () => get<RestaurantDetail>(`/restaurants/${slug}`),
    staleTime: 60_000,
  });

  /* Derive categories */
  const categories = restaurant
    ? Array.from(new Set(restaurant.menu_items.map(i => i.category ?? "Menu")))
    : [];

  const selectedCat = cat ?? categories[0] ?? null;
  const visibleItems = restaurant
    ? restaurant.menu_items.filter(i => (i.category ?? "Menu") === selectedCat)
    : [];

  if (isLoading) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24">
          <div className="max-w-4xl mx-auto px-6 animate-pulse space-y-6 py-12">
            <div className="h-64 bg-white/5 rounded-2xl" />
            <div className="h-8 bg-white/5 rounded w-1/3" />
            <div className="h-4 bg-white/5 rounded w-1/2" />
          </div>
        </main>
      </>
    );
  }

  if (isError || !restaurant) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 flex items-center justify-center">
          <div className="text-center text-white/40">
            <p className="text-5xl mb-4">😕</p>
            <p className="font-display text-xl mb-2">Restaurant not found</p>
            <button onClick={() => router.push("/restaurants")} className="btn-ghost mt-4">
              Back to restaurants
            </button>
          </div>
        </main>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <main className="min-h-screen bg-obsidian-950 pt-20 pb-20">
        {/* Cover */}
        <div className="relative h-72 overflow-hidden">
          {restaurant.cover_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={restaurant.cover_url}
              alt={restaurant.name}
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full bg-obsidian-800 flex items-center justify-center">
              <span className="text-8xl opacity-20">🍽️</span>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-obsidian-950 via-obsidian-950/40 to-transparent" />

          {/* Back button */}
          <button
            onClick={() => router.back()}
            className="absolute top-6 left-6 w-9 h-9 glass rounded-xl flex items-center justify-center hover:bg-white/15 transition-colors"
          >
            <ArrowLeft size={16} />
          </button>
        </div>

        <div className="max-w-4xl mx-auto px-6">
          {/* Info */}
          <div className="relative -mt-12 mb-8">
            <div className="card-glass p-6">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h1 className="font-display font-bold text-2xl sm:text-3xl mb-1">{restaurant.name}</h1>
                  {restaurant.cuisine_type && (
                    <p className="text-gold-400/80 text-sm mb-2">{restaurant.cuisine_type}</p>
                  )}
                  {restaurant.description && (
                    <p className="text-white/40 text-sm leading-relaxed max-w-lg">{restaurant.description}</p>
                  )}
                </div>
                {restaurant.rating != null && (
                  <div className="flex items-center gap-1.5 glass px-3 py-1.5 rounded-xl shrink-0">
                    <Star size={14} className="text-gold-400 fill-gold-400" />
                    <span className="font-semibold text-sm">{restaurant.rating.toFixed(1)}</span>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap gap-4 mt-4 text-xs text-white/40">
                {restaurant.avg_delivery_minutes != null && (
                  <span className="flex items-center gap-1.5">
                    <Clock size={12} className="text-gold-500/50" />
                    {restaurant.avg_delivery_minutes} min
                  </span>
                )}
                {restaurant.delivery_fee != null && (
                  <span className="flex items-center gap-1.5">
                    <Bike size={12} className="text-gold-500/50" />
                    {formatPrice(restaurant.delivery_fee)} delivery
                  </span>
                )}
                {restaurant.min_order != null && (
                  <span className="flex items-center gap-1.5">
                    <ShoppingCart size={12} className="text-gold-500/50" />
                    Min {formatPrice(restaurant.min_order)}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Category tabs */}
          {categories.length > 1 && (
            <div className="flex gap-2 overflow-x-auto pb-2 mb-6 scrollbar-none">
              {categories.map(c => (
                <button
                  key={c}
                  onClick={() => setCat(c)}
                  className={cn(
                    "shrink-0 px-4 py-1.5 rounded-full text-sm font-medium transition-all",
                    selectedCat === c
                      ? "bg-gold-500 text-obsidian-950"
                      : "glass border border-white/10 text-white/50 hover:text-white/80"
                  )}
                >
                  {c}
                </button>
              ))}
            </div>
          )}

          {/* Menu */}
          <AnimatePresence mode="wait">
            <motion.div
              key={selectedCat ?? "all"}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="grid grid-cols-1 sm:grid-cols-2 gap-4"
            >
              {visibleItems.length === 0 ? (
                <div className="col-span-full text-center py-16 text-white/30">
                  <p className="text-4xl mb-3">📋</p>
                  <p>No items in this category</p>
                </div>
              ) : (
                visibleItems.map(item => (
                  <MenuItemCard key={item.id} item={item} restaurantId={restaurant.id} restaurantName={restaurant.name} />
                ))
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
      <Footer />
    </>
  );
}
