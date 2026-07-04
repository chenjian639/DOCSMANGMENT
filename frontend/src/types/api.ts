export interface ApiResponse<T = any> {
  data: T
  meta?: PaginationMeta
}

export interface PaginationMeta {
  total: number
  page: number
  page_size: number
  next_cursor?: string
}

export interface ApiError {
  error: {
    code: string
    message: string
    details?: any[]
  }
}

export interface PaginationParams {
  page?: number
  page_size?: number
  cursor?: string
}
