import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { CartItem, MenuItem } from "@/lib/types";

interface CartState {
  items: CartItem[];
  isOpen: boolean;
  restaurantId: string | null;
  restaurantName: string | null;
  deliveryFee: number;
  minOrder: number;

  // Actions
  addItem: (
    item: MenuItem,
    restaurantId: string,
    restaurantName: string,
    fees?: { deliveryFee: number; minOrder: number }
  ) => void;
  removeItem: (menuItemId: string) => void;
  updateQuantity: (menuItemId: string, quantity: number) => void;
  clearCart: () => void;
  openCart: () => void;
  closeCart: () => void;
  toggleCart: () => void;

  // Derived
  total: () => number;
  itemCount: () => number;
}

/**
 * Derived values as selectors over the state they are given. Use these in
 * components (useCart(selectTotal)) instead of calling total()/itemCount():
 * those helpers read the store's *current* state, which ignores the initial-state
 * snapshot React uses while hydrating and causes server/client HTML mismatches.
 */
export const selectTotal = (s: Pick<CartState, "items">) =>
  s.items.reduce((sum, i) => sum + i.menuItem.price * i.quantity, 0);
export const selectItemCount = (s: Pick<CartState, "items">) =>
  s.items.reduce((sum, i) => sum + i.quantity, 0);

export const useCart = create<CartState>()(
  persist(
    (set, get) => ({
      items: [],
      isOpen: false,
      restaurantId: null,
      restaurantName: null,
      deliveryFee: 0,
      minOrder: 0,

      addItem: (menuItem, restaurantId, restaurantName, fees) => {
        const { items, restaurantId: currentRestaurantId } = get();

        // If adding from a different restaurant, clear first
        if (currentRestaurantId && currentRestaurantId !== restaurantId) {
          if (
            !window.confirm(
              "Adding items from a different restaurant will clear your current cart. Continue?"
            )
          ) {
            return;
          }
          set({ items: [], restaurantId: null, restaurantName: null, deliveryFee: 0, minOrder: 0 });
        }

        const existing = items.find((i) => i.menuItem.id === menuItem.id);
        if (existing) {
          set({
            items: items.map((i) =>
              i.menuItem.id === menuItem.id
                ? { ...i, quantity: i.quantity + 1 }
                : i
            ),
          });
        } else {
          set({
            items: [...items, { menuItem, quantity: 1, restaurantId, restaurantName }],
            restaurantId,
            restaurantName,
            ...(fees ?? {}),
          });
        }
      },

      removeItem: (menuItemId) => {
        const items = get().items.filter((i) => i.menuItem.id !== menuItemId);
        set({
          items,
          restaurantId: items.length ? get().restaurantId : null,
          restaurantName: items.length ? get().restaurantName : null,
        });
      },

      updateQuantity: (menuItemId, quantity) => {
        if (quantity <= 0) {
          get().removeItem(menuItemId);
          return;
        }
        set({
          items: get().items.map((i) =>
            i.menuItem.id === menuItemId ? { ...i, quantity } : i
          ),
        });
      },

      clearCart: () =>
        set({ items: [], restaurantId: null, restaurantName: null, deliveryFee: 0, minOrder: 0 }),

      openCart:   () => set({ isOpen: true }),
      closeCart:  () => set({ isOpen: false }),
      toggleCart: () => set((s) => ({ isOpen: !s.isOpen })),

      total: () =>
        get().items.reduce(
          (sum, i) => sum + i.menuItem.price * i.quantity,
          0
        ),

      itemCount: () =>
        get().items.reduce((sum, i) => sum + i.quantity, 0),
    }),
    {
      name: "orderoasis-cart",
      // Read after the first paint (see StoreHydrator) so server and client HTML match.
      skipHydration: true,
    }
  )
);
