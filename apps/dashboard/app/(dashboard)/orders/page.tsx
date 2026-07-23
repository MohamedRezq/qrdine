'use client'

import { useState } from 'react'
import { RefreshCw, Clock } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { useOrders, useUpdateOrderStatus } from '@/hooks/useOrders'
import { formatCurrency, formatRelativeTime, ORDER_STATUS_COLOR } from '@/lib/utils'
import { cn } from '@/lib/utils'

const STATUSES = ['pending', 'confirmed', 'preparing', 'ready', 'served', 'completed', 'cancelled']
const NEXT_STATUS: Record<string, string> = {
  pending: 'confirmed',
  confirmed: 'preparing',
  preparing: 'ready',
  ready: 'served',
  served: 'completed',
}

export default function OrdersPage() {
  const [filter, setFilter] = useState('pending')
  const { data, isLoading, refetch, isRefetching } = useOrders({ status: filter })
  const updateStatus = useUpdateOrderStatus()

  const orders = data?.data ?? []

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Orders</h1>
          <p className="text-sm text-slate-500 mt-0.5">Live order feed · auto-refreshes every 15s</p>
        </div>
        <button
          onClick={() => refetch()}
          className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 transition"
        >
          <RefreshCw className={cn('h-4 w-4', isRefetching && 'animate-spin')} />
          Refresh
        </button>
      </div>

      {/* Filter pills */}
      <div className="flex flex-wrap gap-2">
        {STATUSES.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={cn(
              'rounded-full px-3 py-1 text-xs font-medium capitalize transition',
              filter === s
                ? 'bg-[#0D6B56] text-white'
                : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50',
            )}
          >
            {s}
          </button>
        ))}
      </div>

      {/* Orders grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {isLoading &&
          Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-40 rounded-xl bg-slate-100 animate-pulse" />
          ))}
        {orders.map((order: any) => (
          <Card key={order.id}>
            <CardContent className="p-4">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <p className="font-bold text-slate-900">#{order.order_number}</p>
                  <p className="text-xs text-slate-500">
                    {order.table_number ? `Table ${order.table_number}` : order.channel}
                  </p>
                </div>
                <span className={cn('text-xs px-2 py-0.5 rounded-full border capitalize', ORDER_STATUS_COLOR[order.status])}>
                  {order.status}
                </span>
              </div>

              {/* Items */}
              <div className="space-y-1 mb-3">
                {order.items?.slice(0, 3).map((item: any) => (
                  <p key={item.id} className="text-xs text-slate-600">
                    {item.quantity}× {item.item_name}
                    {item.modifiers?.length > 0 && (
                      <span className="text-slate-400"> · {item.modifiers.map((m: any) => m.option_name).join(', ')}</span>
                    )}
                  </p>
                ))}
                {order.items?.length > 3 && (
                  <p className="text-xs text-slate-400">+{order.items.length - 3} more</p>
                )}
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1 text-xs text-slate-400">
                  <Clock className="h-3 w-3" />
                  {formatRelativeTime(order.created_at)}
                </div>
                <p className="font-semibold text-sm">{formatCurrency(order.total)}</p>
              </div>

              {NEXT_STATUS[order.status] && (
                <button
                  onClick={() => updateStatus.mutate({ id: order.id, status: NEXT_STATUS[order.status] })}
                  disabled={updateStatus.isPending}
                  className="mt-3 w-full rounded-lg bg-[#0D6B56] py-2 text-xs font-semibold text-white hover:bg-[#0A5A47] disabled:opacity-60 capitalize transition"
                >
                  Mark as {NEXT_STATUS[order.status]}
                </button>
              )}
            </CardContent>
          </Card>
        ))}
        {!isLoading && orders.length === 0 && (
          <div className="col-span-full text-center py-16 text-slate-400">
            <ShoppingBagEmpty />
            <p className="mt-2 text-sm">No {filter} orders</p>
          </div>
        )}
      </div>
    </div>
  )
}

function ShoppingBagEmpty() {
  return (
    <svg className="mx-auto h-12 w-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
        d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
    </svg>
  )
}
