export interface OverviewStats {
  total_documents: number
  collections: StatItem[]
  categories: StatItem[]
}

export interface StatItem {
  id: number
  name: string
  count: number
}

export interface TrendData {
  labels: string[]
  data: number[]
}
