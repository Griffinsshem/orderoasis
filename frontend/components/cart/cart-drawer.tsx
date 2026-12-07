"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X, Trash2, Plus, Minus, ShoppingBag, ArrowRight } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useCart } from "@/store/cart";
import { formatPrice } from "@/lib/utils";

export function CartDrawer() {
  const {
    items,
    isOpen,
    closeCart,
    updateQuantity,
    removeItem,
    total,
    restaurantName,
  } = useCart();

  const orderTotal = total();

  return (
    <>
      {/* Backdrop */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm"
            onClick={closeCart}
          />
        )}
      </AnimatePresence>

      {/* Drawer */}
      <AnimatePresence>
        {isOpen && (
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ duration: 0.35, ease: [0.19, 1, 0.22, 1] }}
            className="fixed right-0 top-0 bottom-0 z-50 w-full max-w-md flex flex-col"
            style={{
              background: "linear-gradient(to bottom, #0c0c18, #080810)",
              borderLeft: "1px solid rgba(255,255,255,0.08)",
            }}
          >
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-5 border-b border-white/[0.06]">
              <div>
                <h2 className="font-display font-bold text-xl">Your Cart</h2>
                {restaurantName && (
                  <p className="text-xs text-white/40 mt-0.5">from {restaurantName}</p>
                )}
              </div>
              <button
                onClick={closeCart}
                className="p-2 rounded-xl glass hover:glass-gold transition-all duration-200 group"
              >
                <X size={18} className="text-white/60 group-hover:text-gold-400" />
              </button>
            </div>

            {/* Items */}
            <div className="flex-1 overflow-y-auto px-6 py-4 space-y-3">
              {items.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full gap-4 py-16">
                  <div className="w-16 h-16 rounded-2xl glass flex items-center justify-center">
                    <ShoppingBag size={24} className="text-white/30" />
                  </div>
                  <div className="text-center">
                    <p className="text-white/60 font-medium">Your cart is empty</p>
                    <p className="text-white/30 text-sm mt-1">
                      Add items from a restaurant to get started
                    </p>
                  </div>
                  <Link
                    href="/restaurants"
                    onClick={closeCart}
                    className="btn-gold text-sm"
                  >
                    Browse restaurants
                  </Link>
                </div>
              ) : (
                <AnimatePresence mode="popLayout">
                  {items.map((item) => (
                    <motion.div
                      key={item.menuItem.id}
                      layout
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, x: 24 }}
                      transition={{ duration: 0.2 }}
                      className="card-glass p-4"
                    >
                      <div className="flex gap-3">
                        {item.menuItem.image_url ? (
                          <div className="relative w-16 h-16 rounded-xl overflow-hidden flex-shrink-0">
                            <Image
                              src={item.menuItem.image_url}
                              alt={item.menuItem.name}
                              fill
                              className="object-cover"
                              sizes="64px"
                            />
                          </div>
                        ) : (
                          <div className="w-16 h-16 rounded-xl bg-obsidian-800 flex-shrink-0" />
                        )}

                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-sm truncate">
                            {item.menuItem.name}
                          </p>
                          <p className="text-gold-400 text-sm font-semibold mt-0.5">
                            {formatPrice(item.menuItem.price * item.quantity)}
                          </p>

                          <div className="flex items-center gap-2 mt-2">
                            <button
                              onClick={() =>
                                updateQuantity(item.menuItem.id, item.quantity - 1)
                              }
                              className="w-7 h-7 rounded-lg glass flex items-center justify-center hover:glass-gold transition-all duration-150 group"
                            >
                              <Minus size={12} className="text-white/60 group-hover:text-gold-400" />
                            </button>
                            <span className="w-6 text-center text-sm font-medium">
                              {item.quantity}
                            </span>
                            <button
                              onClick={() =>
                                updateQuantity(item.menuItem.id, item.quantity + 1)
                              }
                              className="w-7 h-7 rounded-lg glass flex items-center justify-center hover:glass-gold transition-all duration-150 group"
                            >
                              <Plus size={12} className="text-white/60 group-hover:text-gold-400" />
                            </button>
                            <button
                              onClick={() => removeItem(item.menuItem.id)}
                              className="ml-auto w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-500/15 transition-all duration-150 group"
                            >
                              <Trash2 size={12} className="text-white/30 group-hover:text-red-400" />
                            </button>
                          </div>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>
              )}
            </div>

            {/* Footer */}
            {items.length > 0 && (
              <div className="px-6 py-5 border-t border-white/[0.06] space-y-4">
                {/* Totals */}
                <div className="space-y-2">
                  <div className="flex justify-between text-sm text-white/50">
                    <span>Subtotal</span>
                    <span>{formatPrice(orderTotal)}</span>
                  </div>
                  <div className="flex justify-between text-sm text-white/50">
                    <span>Delivery fee</span>
                    <span>Calculated at checkout</span>
                  </div>
                  <div className="flex justify-between font-semibold text-white pt-2 border-t border-white/[0.06]">
                    <span>Total</span>
                    <span className="text-gold-400">{formatPrice(orderTotal)}</span>
                  </div>
                </div>

                <Link
                  href="/cart"
                  onClick={closeCart}
                  className="btn-gold w-full text-center flex items-center justify-center gap-2"
                >
                  Proceed to checkout
                  <ArrowRight size={16} />
                </Link>
              </div>
            )}
          </motion.aside>
        )}
      </AnimatePresence>
    </>
  );
}
