import client from './client'
import type { ApiResponse } from '@/types/api'
import type { OverviewStats, TrendData } from '@/types/stats'

export function getOverviewStats() {
  return client.get<ApiResponse<OverviewStats>>('/stats/overview')
}

export function getTrend(params: { collection_id?: number; category_id?: number; months?: number } = {}) {
  return client.get<ApiResponse<TrendData>>('/stats/trend', { params })
}
