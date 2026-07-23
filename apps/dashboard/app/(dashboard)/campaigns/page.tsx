'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Send, Megaphone } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import api from '@/lib/api'
import { cn } from '@/lib/utils'

const schema = z.object({
  name: z.string().min(1),
  type: z.enum(['sms', 'whatsapp', 'push']),
  message_body: z.string().min(10).max(500),
})

type FormData = z.infer<typeof schema>

const STATUS_VARIANT: Record<string, any> = {
  draft: 'default',
  scheduled: 'info',
  sending: 'warning',
  sent: 'success',
  failed: 'danger',
}

export default function CampaignsPage() {
  const qc = useQueryClient()
  const [showForm, setShowForm] = useState(false)

  const { data: campaigns = [], isLoading } = useQuery({
    queryKey: ['campaigns'],
    queryFn: async () => {
      const { data } = await api.get('/campaigns')
      return data
    },
  })

  const createCampaign = useMutation({
    mutationFn: async (values: FormData) => {
      const { data } = await api.post('/campaigns', values)
      return data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['campaigns'] })
      setShowForm(false)
    },
  })

  const sendCampaign = useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post(`/campaigns/${id}/send`)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['campaigns'] }),
  })

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { type: 'sms' },
  })

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Campaigns</h1>
          <p className="text-sm text-slate-500 mt-0.5">SMS & WhatsApp marketing campaigns</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 rounded-lg bg-[#0D6B56] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0A5A47] transition"
        >
          <Plus className="h-4 w-4" />
          New Campaign
        </button>
      </div>

      {/* Create form */}
      {showForm && (
        <Card>
          <CardHeader><CardTitle>Create Campaign</CardTitle></CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit((v) => createCampaign.mutate(v))} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Campaign Name</label>
                  <input
                    {...register('name')}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20"
                    placeholder="Summer promo"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Channel</label>
                  <select
                    {...register('type')}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20"
                  >
                    <option value="sms">SMS</option>
                    <option value="whatsapp">WhatsApp</option>
                    <option value="push">Push</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Message</label>
                <textarea
                  {...register('message_body')}
                  rows={3}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20 resize-none"
                  placeholder="Hi {name}, enjoy 20% off your next visit! Use code: SUMMER20"
                />
              </div>
              <div className="flex gap-3">
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="rounded-lg bg-[#0D6B56] px-5 py-2 text-sm font-semibold text-white hover:bg-[#0A5A47] disabled:opacity-50 transition"
                >
                  Save Draft
                </button>
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="rounded-lg border border-slate-200 px-5 py-2 text-sm text-slate-600 hover:bg-slate-50 transition"
                >
                  Cancel
                </button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Campaign list */}
      <div className="space-y-3">
        {isLoading && Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="h-20 rounded-xl bg-slate-100 animate-pulse" />
        ))}
        {campaigns.map((c: any) => (
          <Card key={c.id}>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="h-10 w-10 rounded-lg bg-emerald-50 flex items-center justify-center shrink-0">
                <Megaphone className="h-5 w-5 text-[#0D6B56]" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <p className="font-medium text-slate-900">{c.name}</p>
                  <Badge variant={STATUS_VARIANT[c.status] ?? 'default'}>{c.status}</Badge>
                  <span className="text-xs text-slate-400 uppercase">{c.type}</span>
                </div>
                <p className="text-xs text-slate-500 truncate mt-0.5">{c.message_body}</p>
                {c.status === 'sent' && (
                  <p className="text-xs text-slate-400 mt-0.5">
                    Sent to {c.total_sent} · Delivered {c.total_delivered} · Converted {c.total_converted}
                  </p>
                )}
              </div>
              {c.status === 'draft' && (
                <button
                  onClick={() => sendCampaign.mutate(c.id)}
                  disabled={sendCampaign.isPending}
                  className="flex items-center gap-2 rounded-lg bg-[#0D6B56] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#0A5A47] disabled:opacity-50 transition"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send Now
                </button>
              )}
            </CardContent>
          </Card>
        ))}
        {!isLoading && campaigns.length === 0 && (
          <div className="text-center py-16 text-slate-400">
            <Megaphone className="mx-auto h-10 w-10 mb-3" />
            <p className="text-sm">No campaigns yet. Create your first one!</p>
          </div>
        )}
      </div>
    </div>
  )
}
