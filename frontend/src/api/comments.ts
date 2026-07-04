import client from './client'
import type { ApiResponse, PaginationMeta } from '@/types/api'
import type { CommentItem, CommentCreateData } from '@/types/comment'

export function listComments(documentId: number, params: Record<string, any> = {}) {
  return client.get<ApiResponse<CommentItem[]> & { meta: PaginationMeta }>(
    `/documents/${documentId}/comments`,
    { params }
  )
}

export function createComment(documentId: number, data: CommentCreateData) {
  return client.post<ApiResponse<{ comment_id: number }>>(
    `/documents/${documentId}/comments`,
    data
  )
}

export function batchCreateComments(documentId: number, comments: CommentCreateData[]) {
  return client.post<ApiResponse<{ count: number }>>(
    `/documents/${documentId}/comments/batch`,
    { comments }
  )
}
