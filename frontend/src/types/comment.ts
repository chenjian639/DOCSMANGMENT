export interface CommentItem {
  comment_id: number
  document_id: number
  user_id?: number
  content: string
  created_at?: string
}

export interface CommentCreateData {
  content: string
}
