"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Trash2, Plus, Minus, MapPin } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useCart, selectTotal } from "@/store/cart";
import { useAuth } from "@/store/auth";
import { post } from "@/lib/api";
import type { Order } from "@/lib/types";
import { formatPrice, getErrorMessage } from "@/lib/utils";
import { Footer } from "@/components/layout/footer";
import toast from "react-hot-toast";

const VAT_RATE  = 0.16;

const addressSchema = z.object({
  street:       z.string().min(3, "Street required"),
  city:         z.string().min(2, "City required"),
  instructions: z.string().optional(),
});

type AddressForm = z.infer<typeof addressSchema>;

export default function CartPage() {
  const router       = useRouter();
  const cart         = useCart();
  const isAuth       = useAuth(s => s.user !== null);
  const [submitting, setSubmitting] = useState(false);
  // One key per distinct order. A double click or a retry after a lost connection re-sends
  // the same key, so the server returns the first order instead of creating a second one.
  const attempt = useRef<{ signature: string; key: string } | null>(null);

  const { register, handleSubmit, formState: { errors } } = useForm<AddressForm>({
    resolver: zodResolver(addressSchema),
    defaultValues: { city: "Nairobi" },
  });

  const subtotal    = useCart(selectTotal);
  const deliveryFee = cart.items.length > 0 ? cart.deliveryFee : 0;
  const vatAmount   = (subtotal + deliveryFee) * VAT_RATE; // VAT applies to food + delivery
  const grandTotal  = subtotal + deliveryFee + vatAmount;
  const belowMin    = cart.items.length > 0 && subtotal < cart.minOrder;

  const onSubmit = async (data: AddressForm) => {
    if (!isAuth) { router.push("/auth/login"); return; }
    if (cart.items.length === 0) return;

    setSubmitting(true);
    try {
      const payload = {
        restaurant_id: cart.items[0].restaurantId,
        delivery_address: {
          street:       data.street,
          city:         data.city,
          country:      "Kenya",
          latitude:     null,
          longitude:    null,
          instructions: data.instructions ?? null,
        },
        items: cart.items.map(i => ({
          menu_item_id: i.menuItem.id,
          quantity:     i.quantity,
        })),
      };

      const signature = JSON.stringify(payload);
      if (!attempt.current || attempt.current.signature !== signature) {
        attempt.current = { signature, key: crypto.randomUUID() };
      }
      const order = await post<Order>("/orders", payload, {
        "Idempotency-Key": attempt.current.key,
      });
      attempt.current = null;
      cart.clearCart();
      toast.success("Order placed! 🎉");
      router.push(`/orders/${order.id}`);
    } catch (err: unknown) {
      toast.error(getErrorMessage(err) || "Could not place order. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <main className="min-h-screen bg-obsidian-950 pt-24 pb-20">
        <div className="max-w-4xl mx-auto px-6">
          <h1
            className="font-display font-bold text-3xl mb-8"
          >
            Your Cart
          </h1>

          {cart.items.length === 0 ? (
            <div className="text-center py-24 text-white/30">
              <p className="text-5xl mb-4">🛒</p>
              <p className="font-display text-xl mb-2">Your cart is empty</p>
              <p className="text-sm mb-6">Add items from a restaurant to get started</p>
              <Link href="/restaurants" className="btn-gold">
                Browse restaurants
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">
              {/* Items */}
              <div className="lg:col-span-3 space-y-3">
                  {cart.items.map(item => (
                    <div
                      key={item.menuItem.id}
                      className="card-glass p-4 flex items-center gap-4"
                    >
                      <div className="flex-1 min-w-0">
                        <p className="font-semibold text-sm line-clamp-1">{item.menuItem.name}</p>
                        <p className="text-gold-400 text-sm mt-0.5">{formatPrice(item.menuItem.price)}</p>
                      </div>

                      {/* Qty controls */}
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => cart.updateQuantity(item.menuItem.id, item.quantity - 1)}
                          className="w-7 h-7 glass rounded-lg flex items-center justify-center hover:bg-white/10 transition-colors"
                        >
                          <Minus size={12} />
                        </button>
                        <span className="w-5 text-center text-sm font-semibold">{item.quantity}</span>
                        <button
                          onClick={() => cart.updateQuantity(item.menuItem.id, item.quantity + 1)}
                          className="w-7 h-7 glass rounded-lg flex items-center justify-center hover:bg-white/10 transition-colors"
                        >
                          <Plus size={12} />
                        </button>
                      </div>

                      <p className="text-sm font-semibold w-20 text-right">
                        {formatPrice(item.menuItem.price * item.quantity)}
                      </p>

                      <button
                        onClick={() => cart.removeItem(item.menuItem.id)}
                        className="text-white/25 hover:text-red-400 transition-colors ml-2"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  ))}
              </div>

              {/* Summary + address */}
              <div className="lg:col-span-2 space-y-4">
                {/* Summary */}
                <div className="card-glass p-5 space-y-3 text-sm">
                  <h3 className="font-display font-semibold text-base mb-3">Order Summary</h3>
                  <div className="flex justify-between text-white/50">
                    <span>Subtotal</span>
                    <span>{formatPrice(subtotal)}</span>
                  </div>
                  <div className="flex justify-between text-white/50">
                    <span>VAT (16%)</span>
                    <span>{formatPrice(vatAmount)}</span>
                  </div>
                  <div className="flex justify-between text-white/50">
                    <span>Delivery</span>
                    <span>{formatPrice(deliveryFee)}</span>
                  </div>
                  <div className="border-t border-white/10 pt-3 flex justify-between font-semibold">
                    <span>Total</span>
                    <span className="text-gold-400 text-base">{formatPrice(grandTotal)}</span>
                  </div>
                </div>

                {/* Address */}
                <form onSubmit={handleSubmit(onSubmit)} className="card-glass p-5 space-y-4">
                  <h3 className="font-display font-semibold text-base flex items-center gap-2">
                    <MapPin size={15} className="text-gold-400" /> Delivery Address
                  </h3>

                  <div>
                    <label className="text-xs text-white/50 mb-1 block">Street / Building</label>
                    <input
                      {...register("street")}
                      type="text"
                      placeholder="e.g. Westlands, Sarit Centre"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
                    />
                    {errors.street && <p className="text-red-400 text-xs mt-1">{errors.street.message}</p>}
                  </div>

                  <div>
                    <label className="text-xs text-white/50 mb-1 block">City</label>
                    <input
                      {...register("city")}
                      type="text"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors"
                    />
                  </div>

                  <div>
                    <label className="text-xs text-white/50 mb-1 block">Instructions (optional)</label>
                    <textarea
                      {...register("instructions")}
                      rows={2}
                      placeholder="Delivery instructions…"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-white/25 focus:outline-none focus:border-gold-500/50 transition-colors resize-none"
                    />
                  </div>

                  {!isAuth && (
                    <p className="text-xs text-white/40">
                      You need to{" "}
                      <Link href="/auth/login" className="text-gold-400">sign in</Link>
                      {" "}to place an order.
                    </p>
                  )}

                  {belowMin && (
                    <p className="text-yellow-400/80 text-xs">
                      Minimum order is {formatPrice(cart.minOrder)}. Add {formatPrice(cart.minOrder - subtotal)} more to continue.
                    </p>
                  )}

                  <button
                    type="submit"
                    disabled={submitting || belowMin}
                    className="btn-gold w-full disabled:opacity-50"
                  >
                    {submitting ? "Placing order…" : `Place Order · ${formatPrice(grandTotal)}`}
                  </button>
                </form>
              </div>
            </div>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
