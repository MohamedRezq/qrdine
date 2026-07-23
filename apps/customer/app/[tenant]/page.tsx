'use client'

import { useEffect, useState } from 'react'
import { useParams, useSearchParams } from 'next/navigation'
import { useCartStore } from '@/store/cart'
import { formatCurrency, cn } from '@/lib/utils'
import api from '@/lib/api'

interface Category {
  id: string
  name: string
  name_ar?: string
  items: Item[]
}

interface Item {
  id: string
  name: string
  name_ar?: string
  description?: string
  image_url?: string
  price: number
  status: string
  is_featured: boolean
  is_new: boolean
  calories?: number
}

interface Tenant {
  id: string
  name: string
  name_ar?: string
  logo_url?: string
  primary_color: string
}

export default function MenuPage() {
  const { tenant: tenantSlug } = useParams()
  const searchParams = useSearchParams()
  const tableNumber = searchParams.get('table') || undefined
  const branchId = searchParams.get('branch') || ''

  const [tenant, setTenant] = useState<Tenant | null>(null)
  const [categories, setCategories] = useState<Category[]>([])
  const [activeCategory, setActiveCategory] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const { addItem, setContext } = useCartStore()

  useEffect(() => {
    if (!tenantSlug) return
    Promise.all([
      api.get(`/tenant/${tenantSlug}`),
      api.get(`/tenant/${tenantSlug}/menu`),
    ]).then(([tenantRes, menuRes]) => {
      setTenant(tenantRes.data)
      setCategories(menuRes.data)
      setActiveCategory(menuRes.data[0]?.id ?? null)
      setContext(String(tenantSlug), branchId, 'qr_table', tableNumber)
    }).finally(() => setLoading(false))
  }, [tenantSlug])

  if (loading) {
    return (
      <div className="min-h-screen bg-white">
        <div className="h-48 bg-slate-200 animate-pulse" />
        <div className="p-4 space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-slate-100 animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  const visibleCategories = categories.filter((c) => c.items?.length > 0)

  return (
    <div className="bg-white min-h-screen">
      {/* Hero */}
      <div className="relative h-44 bg-gradient-to-br from-[#0D6B56] to-[#0A5A47]">
        <div className="absolute inset-0 flex flex-col items-center justify-center text-white">
          {tenant?.logo_url && (
            <img src={tenant.logo_url} alt={tenant.name} className="h-14 w-14 rounded-2xl object-cover mb-2" />
          )}
          <h1 className="text-xl font-bold">{tenant?.name}</h1>
          {tableNumber && (
            <span className="mt-1 rounded-full bg-white/20 px-3 py-1 text-xs font-medium">
              Table {tableNumber}
            </span>
          )}
        </div>
      </div>

      {/* Category pills */}
      <div className="sticky top-0 z-10 bg-white border-b border-slate-100 px-4 py-2.5">
        <div className="flex gap-2 overflow-x-auto no-scrollbar">
          {visibleCategories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => {
                setActiveCategory(cat.id)
                document.getElementById(`cat-${cat.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              }}
              className={cn(
                'shrink-0 rounded-full px-4 py-1.5 text-xs font-medium transition',
                activeCategory === cat.id
                  ? 'bg-[#0D6B56] text-white'
                  : 'bg-slate-100 text-slate-600',
              )}
            >
              {cat.name}
            </button>
          ))}
        </div>
      </div>

      {/* Menu sections */}
      <div className="px-4 py-4 space-y-6">
        {visibleCategories.map((cat) => (
          <section key={cat.id} id={`cat-${cat.id}`}>
            <h2 className="text-base font-bold text-slate-900 mb-3">{cat.name}</h2>
            <div className="space-y-3">
              {cat.items
                .filter((i) => i.status === 'available')
                .map((item) => (
                  <div
                    key={item.id}
                    className="flex gap-3 rounded-xl bg-white border border-slate-100 shadow-sm p-3"
                  >
                    {item.image_url && (
                      <img
                        src={item.image_url}
                        alt={item.name}
                        className="h-20 w-20 rounded-lg object-cover shrink-0"
                      />
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-semibold text-slate-900 text-sm leading-snug">{item.name}</p>
                          {item.description && (
                            <p className="text-xs text-slate-400 mt-0.5 line-clamp-2">{item.description}</p>
                          )}
                          {item.calories && (
                            <p className="text-xs text-slate-400 mt-0.5">{item.calories} cal</p>
                          )}
                        </div>
                        {(item.is_featured || item.is_new) && (
                          <span className="shrink-0 text-xs rounded-full bg-amber-100 text-amber-700 px-2 py-0.5 font-medium">
                            {item.is_new ? 'New' : 'Featured'}
                          </span>
                        )}
                      </div>
                      <div className="flex items-center justify-between mt-2">
                        <span className="font-bold text-[#0D6B56] text-sm">{formatCurrency(item.price)}</span>
                        <button
                          onClick={() =>
                            addItem({
                              item_id: item.id,
                              item_name: item.name,
                              item_name_ar: item.name_ar,
                              unit_price: item.price,
                              quantity: 1,
                              modifiers: [],
                            })
                          }
                          className="flex h-8 w-8 items-center justify-center rounded-full bg-[#0D6B56] text-white text-xl leading-none hover:bg-[#0A5A47] transition"
                        >
                          +
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
