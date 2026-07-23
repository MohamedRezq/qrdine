'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Save, TrendingUp, Star, Users, DollarSign } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { StatCard } from '@/components/ui/StatCard'
import { useLoyaltyROI } from '@/hooks/useAnalytics'
import { formatCurrency, formatNumber, formatPercent } from '@/lib/utils'
import api from '@/lib/api'

const schema = z.object({
  points_per_egp: z.number().min(0.1),
  points_per_egp_redeem: z.number().min(1),
  min_points_to_redeem: z.number().min(1),
  max_redeem_percent: z.number().min(1).max(100),
  points_expire_after_days: z.number().min(1),
  silver_threshold: z.number().min(1),
  gold_threshold: z.number().min(1),
  platinum_threshold: z.number().min(1),
  bronze_multiplier: z.number().min(0.1),
  silver_multiplier: z.number().min(0.1),
  gold_multiplier: z.number().min(0.1),
  platinum_multiplier: z.number().min(0.1),
})

type FormData = z.infer<typeof schema>

export default function LoyaltyPage() {
  const qc = useQueryClient()
  const { data: roi } = useLoyaltyROI('30d')
  const { data: program, isLoading } = useQuery({
    queryKey: ['loyalty', 'program'],
    queryFn: async () => {
      const { data } = await api.get('/loyalty/program')
      return data
    },
  })

  const {
    register,
    handleSubmit,
    formState: { isDirty, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    values: program,
  })

  const save = useMutation({
    mutationFn: async (values: FormData) => {
      const { data } = await api.put('/loyalty/program', values)
      return data
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['loyalty', 'program'] }),
  })

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Loyalty Program</h1>
        <p className="text-sm text-slate-500 mt-0.5">Configure points, tiers, and redemption rules</p>
      </div>

      {/* ROI KPIs */}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Loyalty Revenue" value={formatCurrency(roi?.revenue_from_loyalty_customers ?? 0)} icon={DollarSign} iconColor="text-brand-500" />
        <StatCard title="AOV Lift" value={formatPercent(roi?.aov_lift_percent ?? 0)} icon={TrendingUp} iconColor="text-green-500" change={roi?.aov_lift_percent} />
        <StatCard title="Redemption Rate" value={formatPercent(roi?.redemption_rate ?? 0)} icon={Star} iconColor="text-amber-500" />
        <StatCard title="New Enrollments" value={formatNumber(roi?.new_enrollments ?? 0)} icon={Users} iconColor="text-purple-500" />
      </div>

      {/* Program Settings */}
      <Card>
        <CardHeader>
          <CardTitle>Program Settings</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-3">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="h-10 rounded-lg bg-slate-100 animate-pulse" />
              ))}
            </div>
          ) : (
            <form onSubmit={handleSubmit((v) => save.mutate(v))} className="space-y-5">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <Field label="Points per EGP spent" {...register('points_per_egp', { valueAsNumber: true })} type="number" step="0.1" />
                <Field label="EGP value per point (redemption)" {...register('points_per_egp_redeem', { valueAsNumber: true })} type="number" step="0.1" hint="Points needed to earn 1 EGP" />
                <Field label="Min points to redeem" {...register('min_points_to_redeem', { valueAsNumber: true })} type="number" />
                <Field label="Max redemption % of order" {...register('max_redeem_percent', { valueAsNumber: true })} type="number" max="100" />
                <Field label="Points expire after (days)" {...register('points_expire_after_days', { valueAsNumber: true })} type="number" />
              </div>

              <hr className="border-slate-100" />
              <h4 className="text-sm font-semibold text-slate-700">Tier Thresholds (total points earned)</h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                <Field label="Silver threshold" {...register('silver_threshold', { valueAsNumber: true })} type="number" />
                <Field label="Gold threshold" {...register('gold_threshold', { valueAsNumber: true })} type="number" />
                <Field label="Platinum threshold" {...register('platinum_threshold', { valueAsNumber: true })} type="number" />
              </div>

              <hr className="border-slate-100" />
              <h4 className="text-sm font-semibold text-slate-700">Tier Multipliers (points earning boost)</h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
                <Field label="Bronze (1.0x)" {...register('bronze_multiplier', { valueAsNumber: true })} type="number" step="0.05" />
                <Field label="Silver" {...register('silver_multiplier', { valueAsNumber: true })} type="number" step="0.05" />
                <Field label="Gold" {...register('gold_multiplier', { valueAsNumber: true })} type="number" step="0.05" />
                <Field label="Platinum" {...register('platinum_multiplier', { valueAsNumber: true })} type="number" step="0.05" />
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
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function Field({ label, hint, ...props }: { label: string; hint?: string } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">{label}</label>
      <input
        {...props}
        className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56] focus:ring-2 focus:ring-[#0D6B56]/20 transition"
      />
      {hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
    </div>
  )
}
