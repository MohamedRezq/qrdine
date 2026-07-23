'use client'

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { UserPlus, Shield, ShieldCheck, ShieldAlert, UserX } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import api from '@/lib/api'
import { useAuthStore } from '@/store/auth'

const ROLE_BADGE: Record<string, { variant: 'default' | 'success' | 'warning' | 'info'; icon: typeof Shield }> = {
  owner: { variant: 'info', icon: ShieldAlert },
  manager: { variant: 'warning', icon: ShieldCheck },
  cashier: { variant: 'default', icon: Shield },
}

export default function StaffPage() {
  const qc = useQueryClient()
  const { role: myRole } = useAuthStore()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '', role: 'cashier' })

  const { data: staffList, isLoading } = useQuery({
    queryKey: ['staff'],
    queryFn: async () => { const { data } = await api.get('/staff'); return data },
  })

  const create = useMutation({
    mutationFn: async () => { await api.post('/staff', form) },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['staff'] }); setShowForm(false); setForm({ name: '', email: '', password: '', role: 'cashier' }) },
  })

  const deactivate = useMutation({
    mutationFn: async (id: string) => { await api.delete(`/staff/${id}`) },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['staff'] }),
  })

  const canManage = myRole === 'owner' || myRole === 'manager'

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Staff</h1>
          <p className="text-sm text-slate-500 mt-0.5">Manage team members and roles</p>
        </div>
        {canManage && (
          <button
            onClick={() => setShowForm(!showForm)}
            className="flex items-center gap-2 rounded-lg bg-[#0D6B56] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#0A5A47] transition"
          >
            <UserPlus className="h-4 w-4" />
            Add Staff
          </button>
        )}
      </div>

      {showForm && (
        <Card>
          <CardHeader><CardTitle>New Staff Member</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <input placeholder="Full name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]" />
              <input placeholder="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]" />
              <input placeholder="Password" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]" />
              <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[#0D6B56]">
                <option value="cashier">Cashier</option>
                <option value="manager">Manager</option>
                {myRole === 'owner' && <option value="owner">Owner</option>}
              </select>
            </div>
            <div className="flex gap-2 mt-4">
              <button onClick={() => create.mutate()} disabled={!form.name || !form.email || !form.password}
                className="rounded-lg bg-[#0D6B56] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#0A5A47] disabled:opacity-50 transition">
                Save
              </button>
              <button onClick={() => setShowForm(false)}
                className="rounded-lg border border-slate-200 px-5 py-2.5 text-sm text-slate-600 hover:bg-slate-50 transition">
                Cancel
              </button>
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent className="p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-100 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                <th className="px-6 py-3">Name</th>
                <th className="px-6 py-3">Email</th>
                <th className="px-6 py-3">Role</th>
                <th className="px-6 py-3">Status</th>
                {myRole === 'owner' && <th className="px-6 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-50">
              {isLoading ? (
                Array.from({ length: 3 }).map((_, i) => (
                  <tr key={i}><td colSpan={5} className="px-6 py-4"><div className="h-5 bg-slate-100 rounded animate-pulse" /></td></tr>
                ))
              ) : (
                (staffList ?? []).map((s: any) => {
                  const rb = ROLE_BADGE[s.role] || ROLE_BADGE.cashier
                  const Icon = rb.icon
                  return (
                    <tr key={s.id} className="hover:bg-slate-50/50">
                      <td className="px-6 py-4 text-sm font-medium text-slate-900">{s.name}</td>
                      <td className="px-6 py-4 text-sm text-slate-500">{s.email}</td>
                      <td className="px-6 py-4">
                        <Badge variant={rb.variant}>
                          <Icon className="h-3 w-3 mr-1 inline" />
                          {s.role}
                        </Badge>
                      </td>
                      <td className="px-6 py-4">
                        <Badge variant={s.is_active ? 'success' : 'danger'}>
                          {s.is_active ? 'Active' : 'Disabled'}
                        </Badge>
                      </td>
                      {myRole === 'owner' && (
                        <td className="px-6 py-4 text-right">
                          {s.is_active && s.role !== 'owner' && (
                            <button onClick={() => deactivate.mutate(s.id)}
                              className="text-xs text-red-500 hover:text-red-700 transition">
                              <UserX className="h-4 w-4 inline mr-1" />
                              Deactivate
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  )
}
