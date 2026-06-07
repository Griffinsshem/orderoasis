/**
 * cartStore.ts — Shopping Cart State (Zustand)
 * ----------------------------------------------
 * Manages the cart: add, remove, update quantity, clear.
 * Cart is persisted to localStorage so it survives page refresh.
 *
 * Security rule: prices are NEVER stored in the cart.
 * The backend recalculates totals from the DB on order placement.
 * We only store menu_item_id and quantity.
 */

import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import type { CartItem } from '@/types/order.types'

interface CartStore {
  // ── STATE ── 
  items: CartItem[]
  restaurant_id: number | null 

  // ── COMPUTED ── 
  totalItems: () => number
  subtotal: () => number

  // ── ACTIONS ── 
  addItem: (item: CartItem, restaurantId: number) => { success: boolean; message?: string }
  removeItem: (menu_item_id: number) => void
  updateQuantity: (menu_item_id: number, quantity: number) => void
  clearCart: () => void
}

const useCartStore = create<CartStore>()(
  persist(
    (set, get) => ({
      // ── INITIAL STATE ── 
      items: [],
      restaurant_id: null,

      // ── COMPUTED ── 
      totalItems: () => get().items.reduce((sum, item) => sum + item.quantity, 0),

      subtotal: () => get().items.reduce(
        (sum, item) => sum + item.price * item.quantity, 0
      ),

      // ── ADD ITEM ── 
      addItem: (item, restaurantId) => {
        const { items, restaurant_id } = get()

        if (restaurant_id && restaurant_id !== restaurantId && items.length > 0) {
          return {
            success: false,
            message: 'Your cart has items from another restaurant. Clear your cart first.',
          }
        }

        const existingIndex = items.findIndex(i => i.menu_item_id === item.menu_item_id)

        if (existingIndex >= 0) {
          const updated = [...items]
          updated[existingIndex] = {
            ...updated[existingIndex],
            quantity: updated[existingIndex].quantity + item.quantity,
          }
          set({ items: updated, restaurant_id: restaurantId })
        } else {
          set({ items: [...items, item], restaurant_id: restaurantId })
        }

        return { success: true }
      },

      // ── REMOVE ITEM ── 
      removeItem: (menu_item_id) => {
        const updated = get().items.filter(i => i.menu_item_id !== menu_item_id)
        set({
          items: updated,
          restaurant_id: updated.length === 0 ? null : get().restaurant_id,
        })
      },

      // ── UPDATE QUANTITY ── 
      updateQuantity: (menu_item_id, quantity) => {
        if (quantity <= 0) {
          get().removeItem(menu_item_id)
          return
        }
        const updated = get().items.map(item =>
          item.menu_item_id === menu_item_id ? { ...item, quantity } : item
        )
        set({ items: updated })
      },

      // ── CLEAR CART ── 
      clearCart: () => set({ items: [], restaurant_id: null }),
    }),
    {
      name: 'orderoasis-cart',
      storage: createJSONStorage(() => localStorage),
    }
  )
)

export default useCartStore
