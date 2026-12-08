"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard, UtensilsCrossed, ShoppingBag,
  TrendingUp, ChevronRight, RefreshCw, Plus,
  ToggleLeft, ToggleRight, Edit2, AlertCircle,
} from "lucide-react";
import { get, post, patch } from "@/lib/api";
import type { Restaurant, MenuItem, Order, OrderStatus } from "@/lib/types";
import { formatPrice, formatDate, cn, STATUS_META, getErrorMessage } from "@/lib/utils";
import { useAuth } from "@/store/auth";
import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";
import toast from "react-hot-toast";

/* ------------------------------------------------------------------ */
/* Types                                                                */
/* ------------------------------------------------------------------ */
interface DashboardStats {
  total_orders: number;
  revenue_today: number;
  revenue_month: number;
  avg_rating: number;
  pending_orders: number;
}

type Tab = "overview" | "orders" | "menu";

const NEXT_STATUS: Partial<Record<OrderStatus, OrderStatus>> = {
  pending:   "confirmed",
  confirmed: "preparing",
  preparing: "ready",
  ready:     "picked_up",
  picked_up: "delivered",
};

/* ------------------------------------------------------------------ */
/* Sub-components                                                       */
/* ------------------------------------------------------------------ */
function StatCard({ label, value, sub, icon: Icon, gold }: {
  label: string; value: string | number; sub?: string;
  icon: React.ElementType; gold?: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="card-glass p-5"
    >
      <div className="flex items-start justify-between mb-3">
        <p className="text-white/40 text-xs font-medium uppercase tracking-wider">{label}</p>
        <div className={cn("w-8 h-8 rounded-lg flex items-center justify-center",
          gold ? "bg-gold-500/15" : "bg-white/5"
        )}>
          <Icon size={14} className={gold ? "text-gold-400" : "text-white/40"} />
        </div>
      </div>
      <p className={cn("font-display font-bold text-2xl", gold && "text-gradient-gold")}>{value}</p>
      {sub && <p className="text-white/30 text-xs mt-1">{sub}</p>}
    </motion.div>
  );
}

function OrderCard({
  order,
  onAdvance,
  advancing,
}: {
  order: Order;
  onAdvance: (id: string, status: OrderStatus) => void;
  advancing: boolean;
}) {
  const meta       = STATUS_META[order.status] ?? STATUS_META.pending;
  const nextStatus = NEXT_STATUS[order.status];

  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: -12 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 12 }}
      className="card-glass p-5"
    >
      <div className="flex items-start justify-between gap-3 mb-3">
        <div>
          <p className="font-mono text-xs text-white/30">#{order.id.slice(0, 8)}</p>
          <p className="font-semibold text-sm mt-0.5">{order.delivery_address.street}, {order.delivery_address.city}</p>
        </div>
        <span className={cn("text-xs font-semibold px-2.5 py-1 rounded-full shrink-0", meta.bg, meta.color)}>
          {meta.label}
        </span>
      </div>

      <div className="space-y-1 mb-4">
        {order.items.map(item => (
          <div key={item.id} className="flex justify-between text-xs text-white/50">
            <span>{item.quantity}× {item.name_snapshot}</span>
            <span>{formatPrice(item.price_snapshot * item.quantity)}</span>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between pt-3 border-t border-white/8">
        <div>
          <p className="text-gold-400 font-semibold text-sm">{formatPrice(order.total_amount)}</p>
          <p className="text-white/25 text-xs">{formatDate(order.created_at)}</p>
        </div>
        {nextStatus && order.status !== "cancelled" && (
          <button
            onClick={() => onAdvance(order.id, nextStatus)}
            disabled={advancing}
            className="btn-gold text-xs py-1.5 px-3 disabled:opacity-50 flex items-center gap-1.5"
          >
            {advancing ? <RefreshCw size={11} className="animate-spin" /> : <ChevronRight size={11} />}
            Mark {STATUS_META[nextStatus]?.label}
          </button>
        )}
      </div>
    </motion.div>
  );
}

function MenuItemRow({
  item,
  onToggle,
}: {
  item: MenuItem;
  onToggle: (id: string, available: boolean) => void;
}) {
  return (
    <div className="flex items-center gap-4 py-3 border-b border-white/5 last:border-0">
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium line-clamp-1">{item.name}</p>
        <p className="text-white/35 text-xs">{item.category} · {formatPrice(item.price)}</p>
      </div>
      <button
        onClick={() => onToggle(item.id, !item.is_available)}
        className="shrink-0 text-white/40 hover:text-gold-400 transition-colors"
        title={item.is_available ? "Mark unavailable" : "Mark available"}
      >
        {item.is_available
          ? <ToggleRight size={22} className="text-gold-400" />
          : <ToggleLeft size={22} />}
      </button>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Page                                                                 */
/* ------------------------------------------------------------------ */
export default function DashboardPage() {
  const user        = useAuth(s => s.user);
  const qc          = useQueryClient();
  const [tab, setTab]           = useState<Tab>("overview");
  const [advancingId, setAdvancingId] = useState<string | null>(null);

  /* Fetch owner's restaurant */
  const { data: restaurant, isLoading: loadingRest } = useQuery<Restaurant>({
    queryKey: ["my-restaurant"],
    queryFn:  () => get<Restaurant>("/restaurants/mine"),
    enabled:  !!user,
  });

  /* Fetch stats */
  const { data: stats } = useQuery<DashboardStats>({
    queryKey: ["dashboard-stats", restaurant?.id],
    queryFn:  () => get<DashboardStats>(`/restaurants/${restaurant!.id}/stats`),
    enabled:  !!restaurant,
    refetchInterval: 60_000,
  });

  /* Fetch active orders */
  const { data: orders = [], isLoading: loadingOrders } = useQuery<Order[]>({
    queryKey: ["restaurant-orders", restaurant?.id],
    queryFn:  () => get<Order[]>(`/restaurants/${restaurant!.id}/orders?status=active`),
    enabled:  !!restaurant,
    refetchInterval: 15_000,
  });

  /* Fetch menu items */
  const { data: menuItems = [], isLoading: loadingMenu } = useQuery<MenuItem[]>({
    queryKey: ["restaurant-menu", restaurant?.id],
    queryFn:  () => get<MenuItem[]>(`/restaurants/${restaurant!.id}/menu`),
    enabled:  !!restaurant,
  });

  /* Advance order status */
  const advanceMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: OrderStatus }) =>
      patch(`/orders/${id}/status`, { status }),
    onMutate: ({ id }) => setAdvancingId(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["restaurant-orders"] });
      toast.success("Order updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
    onSettled: () => setAdvancingId(null),
  });

  /* Toggle menu item availability */
  const toggleMutation = useMutation({
    mutationFn: ({ id, available }: { id: string; available: boolean }) =>
      patch(`/menu/${id}`, { is_available: available }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["restaurant-menu"] });
      toast.success("Menu updated");
    },
    onError: (err) => toast.error(getErrorMessage(err)),
  });

  /* Guard: must be owner */
  if (user && user.role !== "restaurant_owner" && user.role !== "admin") {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 flex items-center justify-center">
          <div className="text-center text-white/40">
            <AlertCircle size={40} className="mx-auto mb-3 text-red-400/60" />
            <p className="font-display text-xl">Access restricted</p>
            <p className="text-sm mt-1">This page is for restaurant owners only.</p>
          </div>
        </main>
        <Footer />
      </>
    );
  }

  if (loadingRest) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 px-6">
          <div className="max-w-5xl mx-auto space-y-4 py-8 animate-pulse">
            <div className="h-8 bg-white/5 rounded w-1/4" />
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[...Array(4)].map((_, i) => <div key={i} className="card-glass h-28" />)}
            </div>
          </div>
        </main>
      </>
    );
  }

  if (!restaurant) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 flex items-center justify-center">
          <div className="text-center space-y-4">
            <UtensilsCrossed size={40} className="mx-auto text-gold-400/50" />
            <p className="font-display text-xl">No restaurant yet</p>
            <p className="text-white/40 text-sm">Register your restaurant to start receiving orders.</p>
            <button
              onClick={() => post("/restaurants", {})}
              className="btn-gold"
            >
              <Plus size={14} /> Register Restaurant
            </button>
          </div>
        </main>
        <Footer />
      </>
    );
  }

  const pendingOrders = orders.filter(o => o.status === "pending");
  const activeOrders  = orders.filter(o => !["delivered", "cancelled"].includes(o.status));

  return (
    <>
      <Navbar />
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-5xl mx-auto px-6">

          {/* Header */}
          <div className="flex items-center justify-between mb-8">
            <div>
              <p className="text-white/35 text-xs font-mono mb-1">Restaurant Dashboard</p>
              <h1 className="font-display font-bold text-3xl">{restaurant.name}</h1>
            </div>
            {pendingOrders.length > 0 && (
              <motion.div
                animate={{ scale: [1, 1.05, 1] }}
                transition={{ repeat: Infinity, duration: 2 }}
                className="glass-gold px-4 py-2 rounded-xl text-sm font-semibold text-gold-400 flex items-center gap-2"
              >
                <span className="w-2 h-2 rounded-full bg-gold-400 animate-pulse" />
                {pendingOrders.length} new order{pendingOrders.length > 1 ? "s" : ""}
              </motion.div>
            )}
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <StatCard
              label="Today's Revenue"
              value={formatPrice(stats?.revenue_today ?? 0)}
              icon={TrendingUp}
              gold
            />
            <StatCard
              label="Monthly Revenue"
              value={formatPrice(stats?.revenue_month ?? 0)}
              icon={TrendingUp}
            />
            <StatCard
              label="Total Orders"
              value={stats?.total_orders ?? 0}
              sub="all time"
              icon={ShoppingBag}
            />
            <StatCard
              label="Avg Rating"
              value={restaurant.rating.toFixed(1)}
              sub={`${restaurant.review_count} reviews`}
              icon={LayoutDashboard}
            />
          </div>

          {/* Tabs */}
          <div className="flex gap-1 glass p-1 rounded-xl mb-6 w-fit">
            {(["overview", "orders", "menu"] as Tab[]).map(t => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={cn(
                  "px-5 py-2 rounded-lg text-sm font-medium capitalize transition-all",
                  tab === t
                    ? "bg-gold-500 text-obsidian-950"
                    : "text-white/50 hover:text-white"
                )}
              >
                {t}
                {t === "orders" && activeOrders.length > 0 && (
                  <span className="ml-2 bg-gold-500/20 text-gold-400 text-xs px-1.5 py-0.5 rounded-full">
                    {activeOrders.length}
                  </span>
                )}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <AnimatePresence mode="wait">
            {/* OVERVIEW */}
            {tab === "overview" && (
              <motion.div
                key="overview"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="grid md:grid-cols-2 gap-6"
              >
                {/* Recent orders preview */}
                <div className="card-glass p-5">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-display font-semibold">Active Orders</h3>
                    <button onClick={() => setTab("orders")} className="text-gold-400 text-xs hover:underline">
                      View all
                    </button>
                  </div>
                  {activeOrders.length === 0 ? (
                    <p className="text-white/25 text-sm text-center py-8">No active orders</p>
                  ) : (
                    <div className="space-y-3">
                      {activeOrders.slice(0, 3).map(order => {
                        const m = STATUS_META[order.status];
                        return (
                          <div key={order.id} className="flex items-center justify-between gap-2">
                            <p className="font-mono text-xs text-white/40">#{order.id.slice(0, 8)}</p>
                            <span className={cn("text-xs font-medium px-2 py-0.5 rounded-full", m.bg, m.color)}>
                              {m.label}
                            </span>
                            <span className="text-sm font-semibold text-gold-400">{formatPrice(order.total_amount)}</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Restaurant details */}
                <div className="card-glass p-5 space-y-3">
                  <h3 className="font-display font-semibold mb-4">Restaurant Info</h3>
                  {[
                    ["Cuisine", restaurant.cuisine_type],
                    ["Address", restaurant.address],
                    ["Delivery Fee", formatPrice(restaurant.delivery_fee)],
                    ["Min Order", formatPrice(restaurant.min_order)],
                    ["Avg Delivery", `${restaurant.avg_delivery_minutes} min`],
                    ["Status", restaurant.is_active ? "Active ✓" : "Inactive"],
                  ].map(([label, value]) => (
                    <div key={label} className="flex justify-between text-sm">
                      <span className="text-white/40">{label}</span>
                      <span className="font-medium">{value}</span>
                    </div>
                  ))}
                  <button className="btn-ghost w-full mt-2 text-xs flex items-center justify-center gap-2">
                    <Edit2 size={12} /> Edit Restaurant
                  </button>
                </div>
              </motion.div>
            )}

            {/* ORDERS */}
            {tab === "orders" && (
              <motion.div
                key="orders"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
              >
                {loadingOrders ? (
                  <div className="space-y-3">
                    {[...Array(3)].map((_, i) => (
                      <div key={i} className="card-glass h-32 animate-pulse" />
                    ))}
                  </div>
                ) : activeOrders.length === 0 ? (
                  <div className="text-center py-24 text-white/25">
                    <ShoppingBag size={36} className="mx-auto mb-3 opacity-30" />
                    <p className="font-display text-lg">No active orders</p>
                    <p className="text-sm mt-1">New orders will appear here in real-time.</p>
                  </div>
                ) : (
                  <div className="grid md:grid-cols-2 gap-4">
                    <AnimatePresence>
                      {activeOrders.map(order => (
                        <OrderCard
                          key={order.id}
                          order={order}
                          onAdvance={(id, status) => advanceMutation.mutate({ id, status })}
                          advancing={advancingId === order.id}
                        />
                      ))}
                    </AnimatePresence>
                  </div>
                )}
              </motion.div>
            )}

            {/* MENU */}
            {tab === "menu" && (
              <motion.div
                key="menu"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="card-glass p-6"
              >
                <div className="flex items-center justify-between mb-5">
                  <h3 className="font-display font-semibold">Menu Items ({menuItems.length})</h3>
                  <button className="btn-gold text-xs py-1.5 px-3 flex items-center gap-1.5">
                    <Plus size={12} /> Add Item
                  </button>
                </div>

                {loadingMenu ? (
                  <div className="space-y-3 animate-pulse">
                    {[...Array(5)].map((_, i) => <div key={i} className="h-10 bg-white/5 rounded" />)}
                  </div>
                ) : menuItems.length === 0 ? (
                  <p className="text-white/25 text-sm text-center py-12">No menu items yet</p>
                ) : (
                  <div>
                    {Object.entries(
                      menuItems.reduce<Record<string, MenuItem[]>>((acc, item) => {
                        (acc[item.category] ??= []).push(item);
                        return acc;
                      }, {})
                    ).map(([category, items]) => (
                      <div key={category} className="mb-6">
                        <p className="text-xs font-semibold text-gold-500/70 uppercase tracking-widest mb-2">
                          {category}
                        </p>
                        {items.map(item => (
                          <MenuItemRow
                            key={item.id}
                            item={item}
                            onToggle={(id, available) => toggleMutation.mutate({ id, available })}
                          />
                        ))}
                      </div>
                    ))}
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </main>
      <Footer />
    </>
  );
}
