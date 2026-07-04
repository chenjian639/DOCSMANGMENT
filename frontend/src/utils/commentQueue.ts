/**
 * Batch comment queue: collects comments for 1 second per document,
 * then flushes as a single batch request. Reduces 10,000 HTTP requests
 * to 1 request per document per second.
 */
import { batchCreateComments } from '@/api/comments'
import type { CommentCreateData } from '@/types/comment'

interface QueueEntry {
  timer: ReturnType<typeof setTimeout> | null
  items: CommentCreateData[]
}

const queues = new Map<number, QueueEntry>()

function flush(documentId: number) {
  const entry = queues.get(documentId)
  if (!entry || entry.items.length === 0) return
  const items = [...entry.items]
  entry.items = []
  entry.timer = null
  batchCreateComments(documentId, items).catch(console.error)
}

export function enqueueComment(documentId: number, comment: CommentCreateData) {
  let entry = queues.get(documentId)
  if (!entry) {
    entry = { timer: null, items: [] }
    queues.set(documentId, entry)
  }
  entry.items.push(comment)
  if (entry.timer !== null) {
    clearTimeout(entry.timer)
  }
  entry.timer = setTimeout(() => flush(documentId), 1000)
}
