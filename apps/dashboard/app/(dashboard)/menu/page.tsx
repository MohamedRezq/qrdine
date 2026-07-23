'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Eye, EyeOff, Pencil, Trash2 } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { formatCurrency } from '@/lib/utils'
import api from '@/lib/api'

export default function MenuPage() {
  const qc = useQueryClient()

  const { data: categories = [], isLoading } = useQuery({
    queryKey: ['menu', 'categories'],
    queryFn: async () => {
      const { data } = await api.get('/menu/categories')
      return data
    },
  })

  const toggleItem = useMutation({
    mutationFn: async ({ id, status }: { id: string; status: string }) => {
      await api.patch(`/menu/items/${id}`, { status })
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['menu'] }),
  })

  if (isLoading) {
    return (
      <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-48 rounded-xl bg-slate-100 animate-pulse" />
        ))}
      </div>
    )
  }

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Menu</h1>
          <p className="text-sm text-slate-500 mt-0.5">{categories.length} categories</p>
        </div>
      </div>

      <div className="space-y-6">
        {categories.map((cat: any) => (
          <Card key={cat.id}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>{cat.name}</CardTitle>
                  {cat.name_ar && <p className="text-xs text-slate-400 mt-0.5 text-right" dir="rtl">{cat.name_ar}</p>}
                </div>
                <Badge variant={cat.is_visible ? 'success' : 'default'}>
                  {cat.is_visible ? 'Visible' : 'Hidden'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              <div className="divide-y divide-slate-100">
                {cat.items?.map((item: any) => (
                  <div key={item.id} className="flex items-center gap-4 px-6 py-3">
                    {item.image_url && (
                      <img src={item.image_url} alt={item.name} className="h-12 w-12 rounded-lg object-cover shrink-0" />
                    )}
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900 text-sm">{item.name}</p>
                      {item.description && (
                        <p className="text-xs text-slate-400 truncate">{item.description}</p>
                      )}
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-sm font-semibold text-[#0D6B56]">{formatCurrency(item.price)}</span>
                        {item.calories && <span className="text-xs text-slate-400">{item.calories} cal</span>}
                        {item.is_featured && <Badge variant="info">Featured</Badge>}
                        {item.is_new && <Badge variant="success">New</Badge>}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        onClick={() => toggleItem.mutate({
                          id: item.id,
                          status: item.status === 'available' ? 'unavailable' : 'available',
                        })}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition"
                        title={item.status === 'available' ? 'Make unavailable' : 'Make available'}
                      >
                        {item.status === 'available' ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
                      </button>
                      <Badge variant={item.status === 'available' ? 'success' : 'default'}>
                        {item.status}
                      </Badge>
                    </div>
                  </div>
                ))}
                {!cat.items?.length && (
                  <p className="px-6 py-4 text-xs text-slate-400">No items in this category yet</p>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
        {categories.length === 0 && (
          <div className="text-center py-16 text-slate-400">
            <p className="text-sm">No menu categories yet.</p>
          </div>
        )}
      </div>
    </div>
  )
}
