<template>
  <div class="document-list">
    <el-card shadow="never" class="search-card">
      <el-form :model="query" inline @submit.prevent="handleSearch">
        <el-form-item label="标题">
          <el-input v-model="query.title" placeholder="全文搜索" clearable style="width: 200px" />
        </el-form-item>
        <el-form-item label="作者">
          <el-input v-model="query.author" placeholder="作者" clearable style="width: 160px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="mt-4">
      <div class="toolbar">
        <div class="toolbar-left">
          <span class="result-stat">共 {{ total }} 条记录</span>
          <el-radio-group v-model="query.sort_by" size="small" @change="handleSearch">
            <el-radio-button value="create_time">按时间</el-radio-button>
            <el-radio-button value="title">按标题</el-radio-button>
          </el-radio-group>
          <el-radio-group v-model="query.sort_order" size="small" @change="handleSearch">
            <el-radio-button value="desc">降序</el-radio-button>
            <el-radio-button value="asc">升序</el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <div v-loading="loading">
        <div v-if="items.length === 0" class="empty-state">
          <el-empty description="暂无文书记录" />
        </div>
        <div v-else class="document-cards">
          <el-card
            v-for="doc in items"
            :key="doc.document_id"
            shadow="hover"
            class="doc-card"
            @click="router.push(`/documents/${doc.document_id}`)"
          >
            <div class="doc-card-header">
              <div class="doc-meta">
                <el-tag size="small" type="primary">{{ doc.collection_name }}</el-tag>
                <el-tag size="small" type="success" v-if="doc.category_name">{{ doc.category_name }}</el-tag>
                <el-tag size="small" type="info" v-if="doc.source_name">{{ doc.source_name }}</el-tag>
              </div>
              <span class="doc-date">{{ doc.create_date || doc.create_time?.slice(0, 10) }}</span>
            </div>
            <h3 class="doc-title">{{ doc.title }}</h3>
            <p class="doc-summary">{{ doc.content?.slice(0, 150) }}{{ (doc.content?.length ?? 0) > 150 ? '...' : '' }}</p>
            <div class="doc-card-footer">
              <span class="doc-org">{{ doc.org_name || '—' }}</span>
              <span class="doc-author">{{ doc.authors || '—' }}</span>
              <div class="doc-actions">
                <el-button size="small" @click.stop="router.push(`/documents/${doc.document_id}/edit`)">编辑</el-button>
                <el-button size="small" type="danger" @click.stop="handleDelete(doc.document_id)">删除</el-button>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <div class="pagination-wrapper" v-if="total > 0">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next, jumper"
          background
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listDocuments } from '@/api/documents'
import { deleteDocument } from '@/api/documents'
import type { DocumentItem } from '@/types/document'

const router = useRouter()
const items = ref<DocumentItem[]>([])
const total = ref(0)
const loading = ref(false)
const currentPage = ref(1)
const pageSize = 20

const query = reactive({
  title: '',
  author: '',
  sort_by: 'create_time',
  sort_order: 'desc',
})

async function fetchData() {
  loading.value = true
  try {
    const res = await listDocuments({
      ...query,
      page: currentPage.value,
      page_size: pageSize,
    })
    items.value = res.data.data
    total.value = res.data.meta?.total || 0
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  currentPage.value = 1
  fetchData()
}

function handleReset() {
  query.title = ''
  query.author = ''
  query.sort_by = 'create_time'
  query.sort_order = 'desc'
  currentPage.value = 1
  fetchData()
}

function handlePageChange(page: number) {
  currentPage.value = page
  fetchData()
}

async function handleDelete(id: number) {
  try {
    await ElMessageBox.confirm('确定要删除该文书吗？', '确认删除', { type: 'warning' })
    await deleteDocument(id)
    ElMessage.success('删除成功')
    fetchData()
  } catch {
    // cancelled
  }
}

onMounted(fetchData)
</script>

<style scoped>
.search-card {
  margin-bottom: 12px;
}

.mt-4 {
  margin-top: 12px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.result-stat {
  font-size: 14px;
  color: #606266;
}

.document-cards {
  display: grid;
  gap: 12px;
}

.doc-card {
  cursor: pointer;
  transition: transform 0.2s;
}

.doc-card:hover {
  transform: translateY(-2px);
}

.doc-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.doc-meta {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.doc-date {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}

.doc-title {
  margin: 0 0 8px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.doc-summary {
  margin: 0 0 12px 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
}

.doc-card-footer {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 12px;
  color: #909399;
  border-top: 1px solid #ebeef5;
  padding-top: 12px;
}

.doc-actions {
  margin-left: auto;
}

.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.empty-state {
  padding: 48px 0;
}
</style>
