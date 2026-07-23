import { type LucideIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

interface StatCardProps {
  title: string
  value: string | number
  change?: number
  icon: LucideIcon
  iconColor?: string
  description?: string
}

export function StatCard({ title, value, change, icon: Icon, iconColor = 'text-brand-500', description }: StatCardProps) {
  const isPositive = change !== undefined && change >= 0

  return (
    <div className="rounded-xl bg-white border border-slate-200 shadow-sm p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
          {change !== undefined && (
            <p className={cn('mt-1 text-xs font-medium', isPositive ? 'text-green-600' : 'text-red-600')}>
              {isPositive ? '↑' : '↓'} {Math.abs(change).toFixed(1)}% vs last period
            </p>
          )}
          {description && <p className="mt-1 text-xs text-slate-400">{description}</p>}
        </div>
        <div className={cn('rounded-lg bg-slate-50 p-2.5', iconColor)}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  )
}
