/**
 * Batch document update queue: collects updates for 2 seconds,
 * then flushes sequentially. Handles optimistic lock version conflicts.
 */
import { updateDocument } from '@/api/documents'
import type { DocumentUpdateData } from '@/types/document'

interface QueuedUpdate {
  documentId: number
  data: DocumentUpdateData
  resolve: (value: any) => void
  reject: (reason: any) => void
}

const updateQueue: QueuedUpdate[] = []
let flushTimer: ReturnType<typeof setTimeout> | null = null

function flush() {
  const batch = [...updateQueue]
  updateQueue.length = 0
  flushTimer = null
  // Process sequentially to handle version conflicts properly
  batch.reduce(
    (promise, item) =>
      promise.then(() =>
        updateDocument(item.documentId, item.data)
          .then(item.resolve)
          .catch(item.reject)
      ),
    Promise.resolve()
  )
}

export function enqueueUpdate(documentId: number, data: DocumentUpdateData): Promise<any> {
  return new Promise((resolve, reject) => {
    updateQueue.push({ documentId, data, resolve, reject })
    if (flushTimer !== null) {
      clearTimeout(flushTimer)
    }
    flushTimer = setTimeout(flush, 2000)
  })
}
