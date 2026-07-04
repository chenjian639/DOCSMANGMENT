import client from './client'
import type { ApiResponse } from '@/types/api'

export function listSources() {
  return client.get<ApiResponse<any[]>>('/sources')
}
