import client from './client'
import type { ApiResponse } from '@/types/api'
import type { CollectionItem } from '@/types/collection'

export function listCollections() {
  return client.get<ApiResponse<CollectionItem[]>>('/collections')
}

export function getCollection(id: number) {
  return client.get<ApiResponse<CollectionItem>>(`/collections/${id}`)
}

export function createCollection(name: string) {
  return client.post<ApiResponse<{ collection_id: number }>>('/collections', { collection_name: name })
}
