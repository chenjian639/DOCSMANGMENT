import client from './client'
import type { ApiResponse } from '@/types/api'
import type { ImageInfo } from '@/types/document'

export function uploadImage(documentId: number, file: File, image_desc?: string) {
  const form = new FormData()
  form.append('file', file)
  if (image_desc) form.append('image_desc', image_desc)
  return client.post<ApiResponse<ImageInfo>>(`/documents/${documentId}/images/upload`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function deleteImage(documentId: number, imageId: number) {
  return client.delete(`/documents/${documentId}/images/${imageId}`)
}
