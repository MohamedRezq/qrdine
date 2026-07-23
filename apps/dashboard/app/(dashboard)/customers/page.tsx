'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { formatCurrency, formatNumber, TIER_COLOR } from '@/lib/utils'
import { cn } from '@/lib/utils'
import api from '@/lib/api'

export default function CustomersPage() {
  const [search, setSearch] = useState('')
  const [tier, setTier] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['customers', { search, tier, page }],
    queryFn: async () => {
      const { data } = await api.get('/customers', {
        params: { search: search || undefined, tier: tier || undefined, page },
      })
      return data
    },
    staleTime: 30_000,
  })

  const customers = data?.data ?? []
  const pagination = data?.pagination

  return (
    <div className="p-6 space-y-5">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Customers</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          {pagination?.total ? `${formatNumber(pagination.total)} total customers` : 'All loyalty members'}
        </p>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            placeholder="Search name, phone, email..."
            className="pl-9 pr-4 py-2 rounded-lg border border-slate-200 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20 transition w-64"
          />
        </div>
        {['', 'bronze', 'silver', 'gold', 'platinum'].map((t) => (
          <button
            key={t}
            onClick={() => { setTier(t); setPage(1) }}
            className={cn(
              'rounded-full px-3 py-1.5 text-xs font-medium capitalize transition',
              tier === t ? 'bg-[#0D6B56] text-white' : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50',
            )}
          >
            {t || 'All tiers'}
          </button>
        ))}
      </div>

      {/* Table */}
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50/50">
                <th className="px-6 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Customer</th>
                <th className="px-6 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wide">Tier</th>
                <th className="px-6 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wide">Points</th>
                <th className="px-6 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wide">Orders</th>
                <th className="px-6 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wide">Total Spend</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {isLoading &&
                Array.from({ length: 10 }).map((_, i) => (
                  <tr key={i}>
                    {Array.from({ length: 5 }).map((_, j) => (
                      <td key={j} className="px-6 py-3">
                        <div className="h-4 rounded bg-slate-100 animate-pulse" />
                      </td>
                    ))}
                  </tr>
                ))}
              {customers.map((c: any) => (
                <tr key={c.id} className="hover:bg-slate-50/50 transition">
                  <td className="px-6 py-4">
                    <p className="font-medium text-slate-900">{c.name || 'Guest'}</p>
                    <p className="text-xs text-slate-400">{c.phone}</p>
                  </td>
                  <td className="px-6 py-4">
                    <span className={cn('capitalize text-xs font-medium px-2 py-0.5 rounded-full border', TIER_COLOR[c.tier])}>
                      {c.tier}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-right font-medium">{formatNumber(c.points_balance)}</td>
                  <td className="px-6 py-4 text-right text-slate-600">{c.total_orders}</td>
                  <td className="px-6 py-4 text-right font-medium">{formatCurrency(c.total_spend)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!isLoading && customers.length === 0 && (
            <p className="text-center text-slate-400 py-16 text-sm">No customers found</p>
          )}
        </div>

        {/* Pagination */}
        {pagination && pagination.total_pages > 1 && (
          <div className="flex items-center justify-between px-6 py-4 border-t border-slate-100">
            <p className="text-xs text-slate-400">
              Page {pagination.page} of {pagination.total_pages}
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={!pagination.has_prev}
                className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600 disabled:opacity-40 hover:bg-slate-50 transition"
              >
                Previous
              </button>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={!pagination.has_next}
                className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600 disabled:opacity-40 hover:bg-slate-50 transition"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </Card>
    </div>
  )
}
