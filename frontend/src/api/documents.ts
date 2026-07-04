import client from './client'
import type { ApiResponse, PaginationMeta } from '@/types/api'
import type { DocumentItem, DocumentDetail, DocumentCreateData, DocumentUpdateData } from '@/types/document'

export function listDocuments(params: Record<string, any> = {}) {
  return client.get<ApiResponse<DocumentItem[]> & { meta: PaginationMeta }>('/documents', { params })
}

export function getDocument(id: number) {
  return client.get<ApiResponse<DocumentDetail>>(`/documents/${id}`)
}

export function createDocument(data: DocumentCreateData) {
  return client.post<ApiResponse<{ document_id: number }>>('/documents', data)
}

export function updateDocument(id: number, data: DocumentUpdateData) {
  return client.put<ApiResponse<{ document_id: number }>>(`/documents/${id}`, data)
}

export function deleteDocument(id: number) {
  return client.delete<ApiResponse<{ document_id: number }>>(`/documents/${id}`)
}
