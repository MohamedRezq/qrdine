'use client'

import { useEffect, useRef, useState } from 'react'
import { Clock, ChefHat, Check, Bell } from 'lucide-react'
import { useOrders, useUpdateOrderStatus } from '@/hooks/useOrders'
import { formatCurrency, formatRelativeTime } from '@/lib/utils'
import { cn } from '@/lib/utils'
import { useAuthStore } from '@/store/auth'

const COLUMNS = [
  { status: 'confirmed', label: 'New Orders', color: 'border-blue-400', icon: Bell },
  { status: 'preparing', label: 'Preparing', color: 'border-amber-400', icon: ChefHat },
  { status: 'ready', label: 'Ready', color: 'border-green-400', icon: Check },
]

const NEXT: Record<string, string> = {
  confirmed: 'preparing',
  preparing: 'ready',
  ready: 'served',
}

export default function KitchenPage() {
  const { tenantId } = useAuthStore()
  const confirmed = useOrders({ status: 'confirmed' })
  const preparing = useOrders({ status: 'preparing' })
  const ready = useOrders({ status: 'ready' })
  const updateStatus = useUpdateOrderStatus()

  const dataMap: Record<string, any[]> = {
    confirmed: confirmed.data?.data ?? [],
    preparing: preparing.data?.data ?? [],
    ready: ready.data?.data ?? [],
  }

  // WebSocket for live updates
  const wsRef = useRef<WebSocket | null>(null)
  useEffect(() => {
    if (!tenantId) return
    const wsUrl = `${(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace('http', 'ws')}/ws/kitchen/${tenantId}`
    try {
      const ws = new WebSocket(wsUrl)
      ws.onmessage = () => {
        confirmed.refetch()
        preparing.refetch()
        ready.refetch()
      }
      wsRef.current = ws
    } catch { /* polling fallback already in useOrders (15s) */ }
    return () => wsRef.current?.close()
  }, [tenantId])

  const advance = (orderId: string, status: string) => {
    const next = NEXT[status]
    if (next) updateStatus.mutate({ id: orderId, status: next })
  }

  return (
    <div className="h-screen bg-slate-900 text-white flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
        <div className="flex items-center gap-3">
          <ChefHat className="h-6 w-6 text-[#0D6B56]" />
          <h1 className="text-lg font-bold">Kitchen Display</h1>
        </div>
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
          <span className="text-xs text-slate-400">Live</span>
        </div>
      </div>

      {/* Columns */}
      <div className="flex-1 grid grid-cols-3 gap-0 overflow-hidden">
        {COLUMNS.map(({ status, label, color, icon: Icon }) => (
          <div key={status} className={cn('flex flex-col border-r border-white/10 last:border-r-0')}>
            {/* Column header */}
            <div className={cn('px-4 py-3 border-b-2', color)}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Icon className="h-4 w-4" />
                  <span className="text-sm font-semibold">{label}</span>
                </div>
                <span className="text-xs bg-white/10 rounded-full px-2 py-0.5">
                  {dataMap[status].length}
                </span>
              </div>
            </div>

            {/* Order cards */}
            <div className="flex-1 overflow-y-auto p-3 space-y-3">
              {dataMap[status].map((order: any) => (
                <div
                  key={order.id}
                  className="bg-white/5 rounded-xl p-4 hover:bg-white/10 transition cursor-pointer"
                  onClick={() => advance(order.id, status)}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-lg font-bold text-white">#{order.order_number}</span>
                    <div className="flex items-center gap-1 text-xs text-slate-400">
                      <Clock className="h-3 w-3" />
                      {formatRelativeTime(order.created_at)}
                    </div>
                  </div>

                  {order.table_number && (
                    <span className="text-xs bg-white/10 rounded px-2 py-0.5 mb-2 inline-block">
                      Table {order.table_number}
                    </span>
                  )}

                  <div className="space-y-1 mt-2">
                    {order.items?.map((item: any) => (
                      <div key={item.id} className="text-sm">
                        <span className="text-amber-400 font-semibold">{item.quantity}×</span>{' '}
                        <span className="text-white">{item.item_name}</span>
                        {item.modifiers?.length > 0 && (
                          <p className="text-xs text-slate-500 ml-5">
                            {item.modifiers.map((m: any) => m.option_name || m.group_name).join(', ')}
                          </p>
                        )}
                        {item.notes && (
                          <p className="text-xs text-red-400 ml-5">Note: {item.notes}</p>
                        )}
                      </div>
                    ))}
                  </div>

                  <button
                    className={cn(
                      'mt-3 w-full rounded-lg py-2 text-sm font-semibold transition',
                      status === 'confirmed' && 'bg-amber-500 text-white hover:bg-amber-600',
                      status === 'preparing' && 'bg-green-500 text-white hover:bg-green-600',
                      status === 'ready' && 'bg-blue-500 text-white hover:bg-blue-600',
                    )}
                    onClick={(e) => { e.stopPropagation(); advance(order.id, status) }}
                  >
                    {status === 'confirmed' && 'Start Preparing'}
                    {status === 'preparing' && 'Mark Ready'}
                    {status === 'ready' && 'Mark Served'}
                  </button>
                </div>
              ))}

              {dataMap[status].length === 0 && (
                <div className="text-center py-12 text-slate-500 text-sm">
                  No orders
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
