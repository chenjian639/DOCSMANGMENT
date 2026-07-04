import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { DocumentItem } from '@/types/document'
import { listDocuments } from '@/api/documents'

export const useDocumentStore = defineStore('document', () => {
  const items = ref<DocumentItem[]>([])
  const total = ref(0)
  const page = ref(1)
  const pageSize = ref(20)
  const loading = ref(false)
  const nextCursor = ref<string | undefined>()

  async function fetchDocuments(params: Record<string, any> = {}) {
    loading.value = true
    try {
      const res = await listDocuments({ page: page.value, page_size: pageSize.value, ...params })
      items.value = res.data.data
      total.value = res.data.meta?.total || 0
      nextCursor.value = res.data.meta?.next_cursor
    } finally {
      loading.value = false
    }
  }

  return { items, total, page, pageSize, loading, nextCursor, fetchDocuments }
})
