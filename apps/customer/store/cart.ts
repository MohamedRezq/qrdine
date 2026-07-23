import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface CartModifier {
  option_id: string
  option_name: string
  group_name: string
  price_delta: number
}

export interface CartItem {
  item_id: string
  item_name: string
  item_name_ar?: string
  unit_price: number
  quantity: number
  modifiers: CartModifier[]
  notes?: string
}

interface CartState {
  tenantSlug: string | null
  branchId: string | null
  channel: string
  tableNumber?: string
  items: CartItem[]
  loyaltyPointsToRedeem: number
  offerCode?: string

  setContext: (tenantSlug: string, branchId: string, channel: string, tableNumber?: string) => void
  addItem: (item: CartItem) => void
  removeItem: (itemId: string) => void
  updateQty: (itemId: string, qty: number) => void
  setPointsToRedeem: (pts: number) => void
  setOfferCode: (code: string) => void
  clearCart: () => void

  subtotal: () => number
  itemCount: () => number
}

export const useCartStore = create<CartState>()(
  persist(
    (set, get) => ({
      tenantSlug: null,
      branchId: null,
      channel: 'qr_table',
      tableNumber: undefined,
      items: [],
      loyaltyPointsToRedeem: 0,
      offerCode: undefined,

      setContext: (tenantSlug, branchId, channel, tableNumber) =>
        set({ tenantSlug, branchId, channel, tableNumber }),

      addItem: (newItem) =>
        set((state) => {
          const existing = state.items.find(
            (i) =>
              i.item_id === newItem.item_id &&
              JSON.stringify(i.modifiers) === JSON.stringify(newItem.modifiers),
          )
          if (existing) {
            return {
              items: state.items.map((i) =>
                i === existing ? { ...i, quantity: i.quantity + newItem.quantity } : i,
              ),
            }
          }
          return { items: [...state.items, newItem] }
        }),

      removeItem: (itemId) =>
        set((state) => ({ items: state.items.filter((i) => i.item_id !== itemId) })),

      updateQty: (itemId, qty) =>
        set((state) => ({
          items:
            qty <= 0
              ? state.items.filter((i) => i.item_id !== itemId)
              : state.items.map((i) => (i.item_id === itemId ? { ...i, quantity: qty } : i)),
        })),

      setPointsToRedeem: (pts) => set({ loyaltyPointsToRedeem: pts }),
      setOfferCode: (code) => set({ offerCode: code }),

      clearCart: () =>
        set({ items: [], loyaltyPointsToRedeem: 0, offerCode: undefined }),

      subtotal: () => {
        const { items } = get()
        return items.reduce((sum, item) => {
          const modTotal = item.modifiers.reduce((m, mod) => m + mod.price_delta, 0)
          return sum + (item.unit_price + modTotal) * item.quantity
        }, 0)
      },

      itemCount: () => get().items.reduce((sum, i) => sum + i.quantity, 0),
    }),
    { name: 'qrdine-cart' },
  ),
)
