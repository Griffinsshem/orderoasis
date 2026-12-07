"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight, Clock } from "lucide-react";
import { get } from "@/lib/api";
import type { Order, PaginatedResponse } from "@/lib/types";
import { formatPrice, formatDate, cn, STATUS_META } from "@/lib/utils";
import { useAuth } from "@/store/auth";
import { Navbar } from "@/components/layout/navbar";
import { Footer } from "@/components/layout/footer";

function OrderRow({ order, index }: { order: Order; index: number }) {
  const meta   = STATUS_META[order.status] ?? STATUS_META.pending;
  const router = useRouter();

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06 }}
      onClick={() => router.push(`/orders/${order.id}`)}
      className="card-glass p-5 cursor-pointer group hover:border-gold-500/20 transition-colors"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span
              className={cn(
                "text-xs font-semibold px-2 py-0.5 rounded-full",
                meta.bg, meta.color
              )}
            >
              {meta.label}
            </span>
            <span className="text-white/30 text-xs font-mono">#{order.id.slice(0, 8)}</span>
          </div>

          <p className="font-semibold text-sm mb-0.5">
            {order.items?.length ?? 0} item{(order.items?.length ?? 0) !== 1 ? "s" : ""}
          </p>

          <div className="flex items-center gap-3 text-white/35 text-xs mt-1">
            <span className="flex items-center gap-1">
              <Clock size={11} />
              {formatDate(order.created_at)}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <p className="text-gold-400 font-semibold">{formatPrice(order.total_amount)}</p>
          <ArrowRight
            size={14}
            className="text-white/20 group-hover:text-gold-400 group-hover:translate-x-0.5 transition-all"
          />
        </div>
      </div>
    </motion.div>
  );
}

export default function OrdersPage() {
  const router  = useRouter();
  const isAuth  = useAuth(s => s.isAuthenticated());

  useEffect(() => {
    if (!isAuth) router.push("/auth/login");
  }, [isAuth, router]);

  const { data, isLoading } = useQuery<PaginatedResponse<Order>>({
    queryKey: ["orders"],
    queryFn:  () => get<PaginatedResponse<Order>>("/orders", { per_page: 20 }),
    enabled:  isAuth,
    staleTime: 30_000,
  });

  const orders = data?.items ?? [];

  return (
    <>
      <Navbar />
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-2xl mx-auto px-6">
          <motion.h1
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            className="font-display font-bold text-3xl mb-8"
          >
            My Orders
          </motion.h1>

          {isLoading && (
            <div className="space-y-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="card-glass p-5 h-20 animate-pulse" />
              ))}
            </div>
          )}

          {!isLoading && orders.length === 0 && (
            <div className="text-center py-24 text-white/30">
              <p className="text-5xl mb-4">📦</p>
              <p className="font-display text-xl mb-2">No orders yet</p>
              <p className="text-sm mb-6">Your order history will appear here</p>
              <Link href="/restaurants" className="btn-gold">Start ordering</Link>
            </div>
          )}

          {!isLoading && orders.length > 0 && (
            <div className="space-y-3">
              {orders.map((o, i) => <OrderRow key={o.id} order={o} index={i} />)}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
