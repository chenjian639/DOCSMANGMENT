<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="flex justify-between items-center">
          <span>{{ collectionName }}（共 {{ total }} 篇）</span>
          <el-button @click="router.back()">返回</el-button>
        </div>
      </template>

      <div v-loading="loading">
        <div v-if="items.length === 0">
          <el-empty description="暂无文书" />
        </div>
        <div v-else>
          <el-card v-for="doc in items" :key="doc.document_id" shadow="hover" class="doc-item" @click="router.push(`/documents/${doc.document_id}`)">
            <h4>{{ doc.title }}</h4>
            <p class="doc-meta">{{ doc.create_date }} · {{ doc.authors || '—' }}</p>
          </el-card>
        </div>
      </div>

      <div class="pagination-wrapper" v-if="total > pageSize">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          background
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { listDocuments } from '@/api/documents'
import type { DocumentItem } from '@/types/document'

const router = useRouter()
const route = useRoute()
const collectionId = Number(route.params.id)
const items = ref<DocumentItem[]>([])
const total = ref(0)
const loading = ref(false)
const collectionName = ref('')
const page = ref(1)
const pageSize = 20

async function fetchData() {
  loading.value = true
  try {
    const res = await listDocuments({ collection_id: collectionId, page: page.value, page_size: pageSize })
    items.value = res.data.data
    total.value = res.data.meta?.total || 0
  } finally {
    loading.value = false
  }
}

onMounted(fetchData)
</script>

<style scoped>
.doc-item {
  cursor: pointer;
  margin-bottom: 8px;
}

.doc-item h4 {
  margin: 0 0 4px 0;
}

.doc-meta {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}
</style>
