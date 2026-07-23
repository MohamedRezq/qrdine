'use client'

import { useCartStore } from '@/store/cart'
import { ShoppingBag } from 'lucide-react'
import Link from 'next/link'
import { useParams } from 'next/navigation'

export default function TenantLayout({ children }: { children: React.ReactNode }) {
  const { tenant } = useParams()
  const itemCount = useCartStore((s) => s.itemCount())

  return (
    <div className="min-h-screen bg-slate-50 pb-24">
      {children}
      {/* Floating cart button */}
      {itemCount > 0 && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 w-[calc(100%-3rem)] max-w-sm">
          <Link
            href={`/${tenant}/cart`}
            className="flex items-center justify-between w-full rounded-2xl bg-[#0D6B56] text-white px-5 py-4 shadow-xl"
          >
            <div className="flex items-center gap-3">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/20 text-sm font-bold">
                {itemCount}
              </span>
              <span className="font-semibold">View Cart</span>
            </div>
            <ShoppingBag className="h-5 w-5" />
          </Link>
        </div>
      )}
    </div>
  )
}
