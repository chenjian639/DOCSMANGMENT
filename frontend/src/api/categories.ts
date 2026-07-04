import client from './client'
import type { ApiResponse } from '@/types/api'
import type { CategoryItem } from '@/types/category'

export function listCategories() {
  return client.get<ApiResponse<CategoryItem[]>>('/categories')
}

export function getCategory(id: number) {
  return client.get<ApiResponse<CategoryItem>>(`/categories/${id}`)
}

export function createCategory(name: string) {
  return client.post<ApiResponse<{ category_id: number }>>('/categories', { category_name: name })
}
