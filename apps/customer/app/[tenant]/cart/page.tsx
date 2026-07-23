'use client'

import { useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { ArrowLeft, Minus, Plus, Trash2, Loader2, Tag, Phone } from 'lucide-react'
import Link from 'next/link'
import { useCartStore } from '@/store/cart'
import { formatCurrency } from '@/lib/utils'
import api from '@/lib/api'

export default function CartPage() {
  const { tenant } = useParams()
  const router = useRouter()
  const { items, updateQty, removeItem, subtotal, clearCart, branchId, channel, tableNumber, setOfferCode, offerCode } = useCartStore()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [phone, setPhone] = useState('')
  const [name, setName] = useState('')
  const [promoCode, setPromoCode] = useState(offerCode || '')
  const [promoStatus, setPromoStatus] = useState<'idle' | 'valid' | 'invalid'>('idle')
  const [promoDetail, setPromoDetail] = useState('')
  const [notes, setNotes] = useState('')

  const total = subtotal()
  const vatAmount = Math.round(total * 0.14 * 100) / 100
  const grandTotal = Math.round((total + vatAmount) * 100) / 100

  const validatePromo = async () => {
    if (!promoCode.trim()) return
    try {
      const { data } = await api.post(`/validate-offer?tenant_slug=${tenant}&code=${promoCode}`)
      setPromoStatus('valid')
      setPromoDetail(data.offer_name + (data.discount_percent ? ` (${data.discount_percent}% off)` : data.discount_amount ? ` (${formatCurrency(data.discount_amount)} off)` : ''))
      setOfferCode(promoCode)
    } catch {
      setPromoStatus('invalid')
      setPromoDetail('Invalid or expired code')
      setOfferCode('')
    }
  }

  const placeOrder = async () => {
    if (items.length === 0) return
    setLoading(true)
    setError('')
    try {
      const { data } = await api.post(`/tenant/${tenant}/orders`, {
        branch_id: branchId,
        channel: channel || 'qr_table',
        table_number: tableNumber,
        offer_code: promoStatus === 'valid' ? promoCode : undefined,
        loyalty_points_to_redeem: 0,
        customer_name: name || undefined,
        customer_phone: phone || undefined,
        customer_notes: notes || undefined,
        items: items.map((i) => ({
          item_id: i.item_id,
          item_name: i.item_name,
          unit_price: i.unit_price,
          quantity: i.quantity,
          modifiers: i.modifiers.map((m) => ({
            option_id: m.option_id,
            group_name: m.group_name,
            option_name: m.option_name,
            price_delta: m.price_delta,
          })),
          notes: i.notes,
        })),
      })
      clearCart()
      router.push(`/${tenant}/order/${data.id}`)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to place order. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  if (items.length === 0) {
    return (
      <div className="min-h-screen bg-white flex flex-col items-center justify-center p-6 text-center">
        <div className="text-5xl mb-4">🛒</div>
        <h2 className="text-lg font-bold text-slate-900">Your cart is empty</h2>
        <p className="text-slate-500 text-sm mt-1">Add items from the menu to get started</p>
        <Link
          href={`/${tenant}`}
          className="mt-5 rounded-2xl bg-[#0D6B56] text-white px-6 py-3 font-semibold text-sm"
        >
          Browse Menu
        </Link>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-28">
      {/* Header */}
      <div className="bg-white border-b border-slate-100 px-4 py-4 flex items-center gap-3">
        <Link href={`/${tenant}`} className="rounded-full p-1.5 text-slate-500 hover:bg-slate-100">
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <h1 className="font-bold text-slate-900">Your Order</h1>
      </div>

      {/* Items */}
      <div className="p-4 space-y-3">
        {items.map((item) => {
          const modTotal = item.modifiers.reduce((s, m) => s + m.price_delta, 0)
          const itemTotal = (item.unit_price + modTotal) * item.quantity

          return (
            <div key={item.item_id} className="bg-white rounded-xl border border-slate-100 p-4">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <p className="font-semibold text-slate-900 text-sm">{item.item_name}</p>
                  {item.modifiers.length > 0 && (
                    <p className="text-xs text-slate-400 mt-0.5">
                      {item.modifiers.map((m) => m.option_name).join(', ')}
                    </p>
                  )}
                  <p className="font-bold text-[#0D6B56] text-sm mt-1">{formatCurrency(itemTotal)}</p>
                </div>
                <button
                  onClick={() => removeItem(item.item_id)}
                  className="text-slate-300 hover:text-red-400 transition p-1"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              <div className="flex items-center gap-3 mt-3">
                <button
                  onClick={() => updateQty(item.item_id, item.quantity - 1)}
                  className="h-8 w-8 rounded-full border border-slate-200 flex items-center justify-center text-slate-600 hover:bg-slate-100 transition"
                >
                  <Minus className="h-3.5 w-3.5" />
                </button>
                <span className="font-semibold text-slate-900 w-6 text-center">{item.quantity}</span>
                <button
                  onClick={() => updateQty(item.item_id, item.quantity + 1)}
                  className="h-8 w-8 rounded-full border border-slate-200 flex items-center justify-center text-slate-600 hover:bg-slate-100 transition"
                >
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          )
        })}
      </div>

      {/* Customer Info */}
      <div className="mx-4 bg-white rounded-xl border border-slate-100 p-4 space-y-3">
        <h3 className="text-sm font-semibold text-slate-700">Your Details (optional, earns loyalty points)</h3>
        <div className="flex items-center gap-2">
          <Phone className="h-4 w-4 text-slate-400 shrink-0" />
          <input
            type="tel"
            placeholder="Phone (e.g. 01012345678)"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]"
          />
        </div>
        <input
          type="text"
          placeholder="Name (optional)"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]"
        />
        <textarea
          placeholder="Special instructions..."
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={2}
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] resize-none"
        />
      </div>

      {/* Promo Code */}
      <div className="mx-4 mt-3 bg-white rounded-xl border border-slate-100 p-4">
        <h3 className="text-sm font-semibold text-slate-700 mb-2">Promo Code</h3>
        <div className="flex gap-2">
          <div className="flex-1 relative">
            <Tag className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Enter code"
              value={promoCode}
              onChange={(e) => { setPromoCode(e.target.value.toUpperCase()); setPromoStatus('idle') }}
              className="w-full rounded-lg border border-slate-200 pl-9 pr-3 py-2 text-sm outline-none focus:border-[#0D6B56] uppercase"
            />
          </div>
          <button
            onClick={validatePromo}
            disabled={!promoCode.trim()}
            className="rounded-lg bg-slate-100 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-200 disabled:opacity-50 transition"
          >
            Apply
          </button>
        </div>
        {promoStatus !== 'idle' && (
          <p className={`mt-2 text-xs ${promoStatus === 'valid' ? 'text-green-600' : 'text-red-500'}`}>
            {promoDetail}
          </p>
        )}
      </div>

      {/* Summary */}
      <div className="mx-4 mt-3 bg-white rounded-xl border border-slate-100 p-4 space-y-2">
        <div className="flex justify-between text-sm text-slate-600">
          <span>Subtotal</span>
          <span>{formatCurrency(total)}</span>
        </div>
        <div className="flex justify-between text-sm text-slate-600">
          <span>VAT (14%)</span>
          <span>{formatCurrency(vatAmount)}</span>
        </div>
        <div className="flex justify-between font-bold text-slate-900 border-t border-slate-100 pt-2">
          <span>Total</span>
          <span>{formatCurrency(grandTotal)}</span>
        </div>
      </div>

      {error && (
        <div className="mx-4 mt-3 rounded-xl bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Place order */}
      <div className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-[480px] p-4 bg-white border-t border-slate-100">
        <button
          onClick={placeOrder}
          disabled={loading}
          className="w-full flex items-center justify-center gap-2 rounded-2xl bg-[#0D6B56] text-white py-4 font-bold text-sm hover:bg-[#0A5A47] disabled:opacity-60 transition"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          Place Order · {formatCurrency(grandTotal)}
        </button>
      </div>
    </div>
  )
}
