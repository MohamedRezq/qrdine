'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { CheckCircle, Clock, ChefHat, Bell } from 'lucide-react'
import Link from 'next/link'
import { formatCurrency } from '@/lib/utils'
import api from '@/lib/api'

const STATUS_STEPS = [
  { key: 'pending', label: 'Order Received', icon: CheckCircle },
  { key: 'confirmed', label: 'Confirmed', icon: CheckCircle },
  { key: 'preparing', label: 'Being Prepared', icon: ChefHat },
  { key: 'ready', label: 'Ready!', icon: Bell },
  { key: 'served', label: 'Served', icon: CheckCircle },
]

export default function OrderTrackingPage() {
  const { tenant, orderId } = useParams()
  const [order, setOrder] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  const fetchOrder = async () => {
    try {
      const { data } = await api.get(`/orders/${orderId}`)
      setOrder(data)
    } catch {
      // silent
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchOrder()

    // Try WebSocket first, fall back to polling
    const wsUrl = `${(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace('http', 'ws')}/ws/order/${orderId}`
    let ws: WebSocket | null = null
    let interval: ReturnType<typeof setInterval> | null = null

    try {
      ws = new WebSocket(wsUrl)
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        if (data.event === 'order_status_changed') {
          fetchOrder()
        }
      }
      ws.onerror = () => {
        // Fall back to polling
        interval = setInterval(fetchOrder, 10_000)
      }
    } catch {
      interval = setInterval(fetchOrder, 10_000)
    }

    return () => {
      ws?.close()
      if (interval) clearInterval(interval)
    }
  }, [orderId])

  if (loading) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center">
        <div className="text-center">
          <div className="h-12 w-12 rounded-full border-4 border-[#0D6B56] border-t-transparent animate-spin mx-auto" />
          <p className="mt-3 text-sm text-slate-500">Loading your order...</p>
        </div>
      </div>
    )
  }

  if (!order) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center p-6 text-center">
        <div>
          <p className="text-slate-500">Order not found</p>
          <Link href={`/${tenant}`} className="mt-3 block text-[#0D6B56] text-sm font-medium">
            Back to menu
          </Link>
        </div>
      </div>
    )
  }

  const currentStepIndex = STATUS_STEPS.findIndex((s) => s.key === order.status)
  const isCompleted = order.status === 'served' || order.status === 'completed'

  return (
    <div className="min-h-screen bg-slate-50 p-4">
      {/* Status */}
      <div className="bg-gradient-to-br from-[#0D6B56] to-[#0A5A47] rounded-2xl p-6 text-white text-center mb-4">
        <p className="text-sm font-medium opacity-80">Order #{order.order_number}</p>
        {order.table_number && <p className="text-xs opacity-60 mt-0.5">Table {order.table_number}</p>}
        <div className="mt-4">
          {isCompleted ? (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-2 text-white" />
              <h2 className="text-2xl font-bold">Enjoy your meal!</h2>
            </>
          ) : (
            <>
              <div className="h-12 w-12 rounded-full border-4 border-white/30 border-t-white animate-spin mx-auto mb-2" />
              <h2 className="text-xl font-bold capitalize">
                {STATUS_STEPS[currentStepIndex]?.label || order.status}
              </h2>
              {order.estimated_prep_minutes && (
                <p className="text-sm opacity-75 mt-1 flex items-center justify-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  ~{order.estimated_prep_minutes} minutes
                </p>
              )}
            </>
          )}
        </div>
      </div>

      {/* Progress steps */}
      <div className="bg-white rounded-2xl border border-slate-100 p-4 mb-4">
        <div className="space-y-3">
          {STATUS_STEPS.map((step, idx) => {
            const done = idx <= currentStepIndex
            const Icon = step.icon
            return (
              <div key={step.key} className="flex items-center gap-3">
                <div className={`h-8 w-8 rounded-full flex items-center justify-center ${done ? 'bg-[#0D6B56]' : 'bg-slate-100'}`}>
                  <Icon className={`h-4 w-4 ${done ? 'text-white' : 'text-slate-400'}`} />
                </div>
                <p className={`text-sm font-medium ${done ? 'text-slate-900' : 'text-slate-400'}`}>
                  {step.label}
                </p>
                {idx === currentStepIndex && !isCompleted && (
                  <span className="ml-auto text-xs bg-[#0D6B56]/10 text-[#0D6B56] px-2 py-0.5 rounded-full font-medium">
                    Now
                  </span>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* Order summary */}
      <div className="bg-white rounded-2xl border border-slate-100 p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Order Summary</h3>
        <div className="space-y-2">
          {order.items?.map((item: any) => (
            <div key={item.id} className="flex justify-between text-sm">
              <span className="text-slate-600">{item.quantity}× {item.item_name}</span>
              <span className="font-medium">{formatCurrency(item.total_price)}</span>
            </div>
          ))}
          <div className="flex justify-between text-sm text-slate-600 border-t border-slate-100 pt-2 mt-2">
            <span>Subtotal</span>
            <span>{formatCurrency(order.subtotal)}</span>
          </div>
          {order.discount_amount > 0 && (
            <div className="flex justify-between text-sm text-green-600">
              <span>Discount</span>
              <span>-{formatCurrency(order.discount_amount)}</span>
            </div>
          )}
          {order.tax_amount > 0 && (
            <div className="flex justify-between text-sm text-slate-600">
              <span>VAT (14%)</span>
              <span>{formatCurrency(order.tax_amount)}</span>
            </div>
          )}
          <div className="flex justify-between font-bold text-slate-900 border-t border-slate-100 pt-2">
            <span>Total</span>
            <span>{formatCurrency(order.total)}</span>
          </div>
          {order.points_earned > 0 && (
            <div className="flex justify-between text-sm text-amber-600 mt-1">
              <span>Points earned</span>
              <span>+{order.points_earned} pts</span>
            </div>
          )}
        </div>
      </div>

      {isCompleted && (
        <Link
          href={`/${tenant}`}
          className="block w-full text-center mt-4 rounded-2xl bg-[#0D6B56] text-white py-3.5 font-bold text-sm hover:bg-[#0A5A47] transition"
        >
          Order Again
        </Link>
      )}
    </div>
  )
}
