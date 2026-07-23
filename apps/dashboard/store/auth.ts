import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  staffId: string | null
  name: string | null
  role: string | null
  tenantId: string | null
  isAuthenticated: boolean
  login: (data: {
    access_token: string
    refresh_token: string
    staff_id: string
    name: string
    role: string
    tenant_id: string
  }) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      staffId: null,
      name: null,
      role: null,
      tenantId: null,
      isAuthenticated: false,
      login: (data) =>
        set({
          accessToken: data.access_token,
          refreshToken: data.refresh_token,
          staffId: data.staff_id,
          name: data.name,
          role: data.role,
          tenantId: data.tenant_id,
          isAuthenticated: true,
        }),
      logout: () =>
        set({
          accessToken: null,
          refreshToken: null,
          staffId: null,
          name: null,
          role: null,
          tenantId: null,
          isAuthenticated: false,
        }),
    }),
    { name: 'qrdine-auth' },
  ),
)
