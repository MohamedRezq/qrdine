'use client'

import { useQuery } from '@tanstack/react-query'
import api from '@/lib/api'

export function useOverview(period = '7d') {
  return useQuery({
    queryKey: ['analytics', 'overview', period],
    queryFn: async () => {
      const { data } = await api.get('/analytics/overview', { params: { period } })
      return data
    },
    staleTime: 60_000,
  })
}

export function useDailyAnalytics(days = 30) {
  return useQuery({
    queryKey: ['analytics', 'daily', days],
    queryFn: async () => {
      const { data } = await api.get('/analytics/daily', { params: { days } })
      return data
    },
    staleTime: 60_000,
  })
}

export function useLoyaltyROI(period = '30d') {
  return useQuery({
    queryKey: ['loyalty', 'roi', period],
    queryFn: async () => {
      const { data } = await api.get('/loyalty/roi', { params: { period } })
      return data
    },
    staleTime: 60_000,
  })
}
