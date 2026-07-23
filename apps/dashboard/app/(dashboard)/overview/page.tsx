'use client'

import { ShoppingBag, TrendingUp, Star, Users, ArrowUpRight } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { StatCard } from '@/components/ui/StatCard'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { useOverview, useDailyAnalytics } from '@/hooks/useAnalytics'
import { useOrders } from '@/hooks/useOrders'
import { formatCurrency, formatNumber, formatRelativeTime, ORDER_STATUS_COLOR } from '@/lib/utils'

export default function OverviewPage() {
  const { data: overview, isLoading: overviewLoading } = useOverview('7d')
  const { data: daily } = useDailyAnalytics(14)
  const { data: liveOrders } = useOrders({ status: 'pending' })

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900">Overview</h1>
        <p className="text-sm text-slate-500 mt-0.5">Last 7 days performance</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Total Revenue"
          value={overviewLoading ? '—' : formatCurrency(overview?.gross_revenue ?? 0)}
          change={overview?.revenue_change ?? 0}
          icon={TrendingUp}
          iconColor="text-brand-500"
        />
        <StatCard
          title="Total Orders"
          value={overviewLoading ? '—' : formatNumber(overview?.total_orders ?? 0)}
          change={overview?.orders_change ?? 0}
          icon={ShoppingBag}
          iconColor="text-blue-500"
        />
        <StatCard
          title="Points Issued"
          value={overviewLoading ? '—' : formatNumber(overview?.points_issued ?? 0)}
          icon={Star}
          iconColor="text-amber-500"
        />
        <StatCard
          title="Avg Order Value"
          value={overviewLoading ? '—' : formatCurrency(overview?.avg_order_value ?? 0)}
          change={overview?.aov_change ?? 0}
          icon={Users}
          iconColor="text-purple-500"
        />
      </div>

      {/* Revenue chart + Live orders */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Revenue trend */}
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle>Revenue Trend — Last 14 Days</CardTitle>
          </CardHeader>
          <CardContent className="pt-2">
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={daily?.slice(-14) ?? []}>
                <defs>
                  <linearGradient id="revGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0D6B56" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#0D6B56" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${v / 1000}K`} />
                <Tooltip formatter={(v) => formatCurrency(Number(v))} />
                <Area
                  type="monotone"
                  dataKey="gross_revenue"
                  stroke="#0D6B56"
                  strokeWidth={2}
                  fill="url(#revGradient)"
                  name="Revenue"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Live orders */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Live Orders</CardTitle>
            <span className="flex h-2 w-2 rounded-full bg-green-500 animate-pulse" />
          </CardHeader>
          <CardContent className="p-0">
            <div className="divide-y divide-slate-100 max-h-64 overflow-y-auto">
              {(liveOrders?.data ?? []).slice(0, 8).map((order: any) => (
                <div key={order.id} className="flex items-center justify-between px-6 py-3">
                  <div>
                    <p className="text-sm font-medium text-slate-900">#{order.order_number}</p>
                    <p className="text-xs text-slate-400">
                      {order.table_number ? `Table ${order.table_number}` : order.channel} ·{' '}
                      {formatRelativeTime(order.created_at)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold">{formatCurrency(order.total)}</p>
                    <span
                      className={`inline-block text-xs px-2 py-0.5 rounded-full border ${ORDER_STATUS_COLOR[order.status]}`}
                    >
                      {order.status}
                    </span>
                  </div>
                </div>
              ))}
              {!liveOrders?.data?.length && (
                <p className="text-center text-sm text-slate-400 py-8">No pending orders</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
