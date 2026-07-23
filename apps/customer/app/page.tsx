'use client'

import { QrCode, Star, Smartphone, Gift, ArrowRight, ChevronRight } from 'lucide-react'

const FEATURES = [
  { icon: QrCode, title: 'Scan & Order', desc: 'Scan the QR code at your table and browse the menu instantly. No app download needed.' },
  { icon: Star, title: 'Earn Points', desc: 'Every order earns loyalty points. The more you visit, the more you earn.' },
  { icon: Gift, title: 'Redeem Rewards', desc: 'Use your points for discounts, free items, and exclusive offers.' },
  { icon: Smartphone, title: 'Track Live', desc: 'Watch your order progress in real-time from your phone.' },
]

const PRICING = [
  { name: 'Starter', price: '1,500', period: '/branch/month', features: ['QR ordering', 'Loyalty program', 'Up to 2 staff', 'Basic analytics'] },
  { name: 'Growth', price: '2,500', period: '/branch/month', features: ['Everything in Starter', 'WhatsApp ordering', 'SMS campaigns', 'Advanced analytics', 'Foodics integration'], popular: true },
  { name: 'Pro', price: '4,000', period: '/branch/month', features: ['Everything in Growth', 'Unlimited staff', 'API access', 'Custom branding', 'Priority support'] },
]

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="flex items-center justify-between px-6 py-4 max-w-6xl mx-auto">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0D6B56]">
            <QrCode className="h-5 w-5 text-white" />
          </div>
          <span className="text-xl font-bold text-slate-900 tracking-tight">QRDine</span>
        </div>
        <div className="flex items-center gap-4">
          <a href="#pricing" className="text-sm text-slate-600 hover:text-slate-900 transition hidden sm:block">Pricing</a>
          <a href="#features" className="text-sm text-slate-600 hover:text-slate-900 transition hidden sm:block">Features</a>
          <a
            href={process.env.NEXT_PUBLIC_DASHBOARD_URL || 'http://localhost:3000'}
            className="rounded-lg bg-[#0D6B56] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0A5A47] transition"
          >
            Dashboard
          </a>
        </div>
      </nav>

      {/* Hero */}
      <section className="text-center px-6 pt-16 pb-20 max-w-4xl mx-auto">
        <div className="inline-flex items-center gap-2 rounded-full bg-[#0D6B56]/10 px-4 py-1.5 text-sm font-medium text-[#0D6B56] mb-6">
          <Star className="h-4 w-4" />
          Order. Earn. Return.
        </div>
        <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 leading-tight">
          QR Ordering + Loyalty<br />
          <span className="text-[#0D6B56]">for Egyptian Restaurants</span>
        </h1>
        <p className="mt-5 text-lg text-slate-500 max-w-2xl mx-auto leading-relaxed">
          Let customers scan, order, and earn loyalty points — all from their phone.
          Boost repeat visits by 40% with automated rewards, birthday offers, and win-back campaigns.
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mt-8">
          <a
            href={process.env.NEXT_PUBLIC_DASHBOARD_URL || 'http://localhost:3000'}
            className="rounded-xl bg-[#0D6B56] px-7 py-3.5 text-sm font-bold text-white hover:bg-[#0A5A47] transition flex items-center gap-2"
          >
            Start Free Trial
            <ArrowRight className="h-4 w-4" />
          </a>
          <a
            href="#features"
            className="rounded-xl border border-slate-200 px-7 py-3.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition"
          >
            See How It Works
          </a>
        </div>
        <p className="mt-4 text-xs text-slate-400">No credit card required. 30-day free trial.</p>
      </section>

      {/* Features */}
      <section id="features" className="bg-slate-50 px-6 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-2xl font-bold text-slate-900 text-center mb-12">Everything your restaurant needs</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="bg-white rounded-2xl p-6 border border-slate-100 shadow-sm">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#0D6B56]/10 mb-4">
                  <Icon className="h-5 w-5 text-[#0D6B56]" />
                </div>
                <h3 className="font-semibold text-slate-900 mb-2">{title}</h3>
                <p className="text-sm text-slate-500 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="px-6 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-2xl font-bold text-slate-900 text-center mb-3">Simple, transparent pricing</h2>
          <p className="text-center text-slate-500 mb-12">Per branch, per month. No hidden fees. Cancel anytime.</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {PRICING.map(({ name, price, period, features, popular }) => (
              <div
                key={name}
                className={`rounded-2xl p-6 border-2 ${popular ? 'border-[#0D6B56] shadow-lg relative' : 'border-slate-100'}`}
              >
                {popular && (
                  <span className="absolute -top-3 left-1/2 -translate-x-1/2 rounded-full bg-[#0D6B56] px-3 py-1 text-xs font-bold text-white">
                    Most Popular
                  </span>
                )}
                <h3 className="text-lg font-bold text-slate-900">{name}</h3>
                <div className="mt-3 flex items-baseline gap-1">
                  <span className="text-3xl font-bold text-slate-900">EGP {price}</span>
                  <span className="text-sm text-slate-400">{period}</span>
                </div>
                <ul className="mt-6 space-y-3">
                  {features.map((f) => (
                    <li key={f} className="flex items-center gap-2 text-sm text-slate-600">
                      <ChevronRight className="h-4 w-4 text-[#0D6B56] shrink-0" />
                      {f}
                    </li>
                  ))}
                </ul>
                <button
                  className={`mt-6 w-full rounded-xl py-3 text-sm font-bold transition ${
                    popular
                      ? 'bg-[#0D6B56] text-white hover:bg-[#0A5A47]'
                      : 'border border-slate-200 text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  Get Started
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#0F1923] text-slate-400 px-6 py-10">
        <div className="max-w-5xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <QrCode className="h-5 w-5 text-[#0D6B56]" />
            <span className="text-white font-semibold">QRDine</span>
          </div>
          <p className="text-sm">Built for Egyptian restaurants. Powered by loyalty.</p>
          <p className="text-xs text-slate-500">&copy; {new Date().getFullYear()} QRDine. All rights reserved.</p>
        </div>
      </footer>
    </div>
  )
}
