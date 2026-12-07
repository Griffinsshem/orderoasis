"use client";

import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowLeft, Clock, MapPin, CheckCircle2, Loader2 } from "lucide-react";
import { get } from "@/lib/api";
import type { Order } from "@/lib/types";
import { formatPrice, formatDate, cn, STATUS_META } from "@/lib/utils";
import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";

const STEPS: Order["status"][] = [
  "pending", "confirmed", "preparing", "ready",
  "picked_up", "delivered",
];

function StatusStep({
  step,
  current,
}: {
  step: Order["status"];
  current: Order["status"];
}) {
  const meta       = STATUS_META[step];
  const stepIdx    = STEPS.indexOf(step);
  const currentIdx = STEPS.indexOf(current);
  const done       = stepIdx < currentIdx;
  const active     = stepIdx === currentIdx;

  return (
    <div className="flex items-center gap-3">
      <div
        className={cn(
          "w-8 h-8 rounded-full flex items-center justify-center shrink-0 transition-all",
          done   && "bg-gold-500/20 border border-gold-500/50",
          active && "bg-gold-500 shadow-gold-sm",
          !done && !active && "bg-white/5 border border-white/10"
        )}
      >
        {done   ? <CheckCircle2 size={14} className="text-gold-400" /> :
         active ? <Loader2 size={14} className="text-obsidian-950 animate-spin" /> :
                  <span className="w-2 h-2 rounded-full bg-white/20" />}
      </div>
      <span
        className={cn(
          "text-sm",
          active ? "text-white font-semibold" : done ? "text-white/50" : "text-white/25"
        )}
      >
        {meta?.label ?? step}
      </span>
    </div>
  );
}

export default function OrderDetailPage() {
  const { id }  = useParams<{ id: string }>();
  const router  = useRouter();

  const { data: order, isLoading, isError } = useQuery<Order>({
    queryKey: ["order", id],
    queryFn:  () => get<Order>(`/orders/${id}`),
    // Refresh every 15 seconds while pending/in-progress
    refetchInterval: (query) => {
      const s = query.state.data?.status;
      if (!s || s === "delivered" || s === "cancelled") return false;
      return 15_000;
    },
  });

  if (isLoading) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 px-6">
          <div className="max-w-2xl mx-auto space-y-4 animate-pulse py-8">
            <div className="h-8 bg-white/5 rounded w-1/3" />
            <div className="card-glass h-48" />
            <div className="card-glass h-32" />
          </div>
        </main>
      </>
    );
  }

  if (isError || !order) {
    return (
      <>
        <Navbar />
        <main className="min-h-screen bg-obsidian-950 pt-24 flex items-center justify-center">
          <div className="text-center text-white/40">
            <p className="text-5xl mb-4">😕</p>
            <p className="font-display text-xl mb-4">Order not found</p>
            <button onClick={() => router.push("/orders")} className="btn-ghost">
              Back to orders
            </button>
          </div>
        </main>
      </>
    );
  }

  const meta         = STATUS_META[order.status] ?? STATUS_META.pending;
  const isCancelled  = order.status === "cancelled";
  const isDelivered  = order.status === "delivered";
  const trackSteps   = isCancelled ? [] : STEPS;

  return (
    <>
      <Navbar />
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-2xl mx-auto px-6">
          {/* Header */}
          <div className="flex items-center gap-3 mb-6">
            <button
              onClick={() => router.back()}
              className="w-9 h-9 glass rounded-xl flex items-center justify-center hover:bg-white/10 transition-colors"
            >
              <ArrowLeft size={16} />
            </button>
            <div>
              <p className="text-white/40 text-xs font-mono">Order #{order.id.slice(0, 8)}</p>
              <h1 className="font-display font-bold text-2xl">Order Details</h1>
            </div>
          </div>

          {/* Status badge */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className={cn(
              "inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-semibold mb-6",
              meta.bg, meta.color
            )}
          >
            <span
              className={cn(
                "w-1.5 h-1.5 rounded-full",
                isDelivered ? "bg-emerald-400" : isCancelled ? "bg-red-400" : "bg-gold-400 animate-pulse"
              )}
            />
            {meta.label}
          </motion.div>

          {/* Tracking timeline */}
          {!isCancelled && (
            <div className="card-glass p-6 mb-4">
              <h3 className="font-display font-semibold mb-5">Tracking</h3>
              <div className="space-y-4 relative">
                {/* Vertical line */}
                <div className="absolute left-4 top-4 bottom-4 w-px bg-white/8" />
                {trackSteps.map(step => (
                  <StatusStep key={step} step={step} current={order.status} />
                ))}
              </div>
            </div>
          )}

          {/* Items */}
          <div className="card-glass p-6 mb-4">
            <h3 className="font-display font-semibold mb-4">Items</h3>
            <div className="space-y-3">
              {order.items?.map(item => (
                <div key={item.id} className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="w-5 h-5 glass rounded text-xs flex items-center justify-center text-white/60 shrink-0">
                      {item.quantity}
                    </span>
                    <span className="text-sm">{item.name_snapshot ?? "Item"}</span>
                  </div>
                  <span className="text-sm text-gold-400 font-medium shrink-0">
                    {formatPrice((item.price_snapshot ?? 0) * item.quantity)}
                  </span>
                </div>
              ))}
            </div>

            <div className="border-t border-white/8 mt-4 pt-4 space-y-2 text-sm">
              <div className="flex justify-between text-white/40">
                <span>Subtotal</span>
                <span>{formatPrice(order.subtotal ?? 0)}</span>
              </div>
              <div className="flex justify-between text-white/40">
                <span>VAT (16%)</span>
                <span>{formatPrice(order.tax_amount ?? 0)}</span>
              </div>
              <div className="flex justify-between text-white/40">
                <span>Delivery</span>
                <span>{formatPrice(order.delivery_fee ?? 0)}</span>
              </div>
              <div className="flex justify-between font-semibold text-base pt-1 border-t border-white/8">
                <span>Total</span>
                <span className="text-gold-400">{formatPrice(order.total_amount)}</span>
              </div>
            </div>
          </div>

          {/* Delivery address */}
          {order.delivery_address && (
            <div className="card-glass p-5">
              <h3 className="font-display font-semibold mb-3 flex items-center gap-2 text-sm">
                <MapPin size={14} className="text-gold-400" /> Delivery Address
              </h3>
              <p className="text-white/50 text-sm">
                {order.delivery_address.street}, {order.delivery_address.city}
              </p>
              {order.delivery_address.instructions && (
                <p className="text-white/30 text-xs mt-1">{order.delivery_address.instructions}</p>
              )}
            </div>
          )}

          <p className="text-white/25 text-xs text-center mt-6 flex items-center justify-center gap-1">
            <Clock size={11} /> Placed {formatDate(order.created_at)}
          </p>
        </div>
      </main>
      <Footer />
    </>
  );
}
