export interface DocumentItem {
  document_id: number
  collection_id: number
  title: string
  content?: string
  create_date?: string
  create_time?: string
  collection_name: string
  category_name?: string
  source_name?: string
  org_name?: string
  authors?: string
  version: number
}

export interface DocumentDetail {
  document_id: number
  collection_id: number
  title: string
  content?: string
  create_date?: string
  create_time?: string
  collection_name?: string
  category_name?: string
  source_name?: string
  org_name?: string
  authors: AuthorInfo[]
  images: ImageInfo[]
  annotations: AnnotationInfo[]
  version: number
  status: number
}

export interface AuthorInfo {
  author_id: number
  author_name: string
  position?: string
}

export interface ImageInfo {
  image_id: number
  image_url?: string
  image_desc?: string
}

export interface AnnotationInfo {
  note_id: number
  note_content?: string
  user_id?: number
  created_at?: string
}

export interface DocumentCreateData {
  title: string
  content?: string
  create_date?: string
  collection_id: number
  source_id?: number
  category_id?: number
  org_id?: number
}

export interface DocumentUpdateData {
  title?: string
  content?: string
  create_date?: string
  collection_id?: number
  source_id?: number
  category_id?: number
  org_id?: number
  version: number
}

export interface DocumentQueryParams {
  title?: string
  author?: string
  collection_id?: number
  category_id?: number
  sort_by?: string
  sort_order?: string
  page?: number
  page_size?: number
  cursor?: string
}
