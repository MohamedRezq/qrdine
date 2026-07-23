'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Save } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import api from '@/lib/api'

export default function SettingsPage() {
  const qc = useQueryClient()

  const { data: tenant } = useQuery({
    queryKey: ['settings', 'tenant'],
    queryFn: async () => {
      const { data } = await api.get('/settings/tenant')
      return data
    },
  })

  const { register, handleSubmit, formState: { isDirty, isSubmitting } } = useForm({
    values: tenant,
  })

  const save = useMutation({
    mutationFn: async (values: any) => {
      const { data } = await api.patch('/settings/tenant', values)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings', 'tenant'] }),
  })

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-500 mt-0.5">Restaurant profile & preferences</p>
      </div>

      <Card>
        <CardHeader><CardTitle>Restaurant Profile</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((v) => save.mutate(v))} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[
                { name: 'name', label: 'Restaurant Name (English)' },
                { name: 'name_ar', label: 'Restaurant Name (Arabic)' },
                { name: 'phone', label: 'Phone Number' },
                { name: 'timezone', label: 'Timezone' },
                { name: 'primary_color', label: 'Brand Color (hex)', type: 'color' },
              ].map(({ name, label, type }) => (
                <div key={name}>
                  <label className="block text-sm font-medium text-slate-700 mb-1">{label}</label>
                  <input
                    {...register(name)}
                    type={type || 'text'}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20 transition"
                  />
                </div>
              ))}
            </div>
            <button
              type="submit"
              disabled={!isDirty || isSubmitting}
              className="flex items-center gap-2 rounded-lg bg-[#0D6B56] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#0A5A47] disabled:opacity-50 transition"
            >
              <Save className="h-4 w-4" />
              Save Changes
            </button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
