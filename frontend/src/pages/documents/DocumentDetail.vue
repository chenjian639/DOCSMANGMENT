<template>
  <div class="document-detail" v-loading="loading">
    <el-card shadow="never" v-if="doc">
      <template #header>
        <div class="detail-header">
          <h2>{{ doc.title }}</h2>
          <div class="detail-actions">
            <el-button type="primary" @click="router.push(`/documents/${doc.document_id}/edit`)">编辑</el-button>
            <el-button @click="router.back()">返回</el-button>
          </div>
        </div>
      </template>

      <div class="detail-meta">
        <el-tag size="small" type="primary">{{ doc.collection_name }}</el-tag>
        <el-tag size="small" type="success" v-if="doc.category_name">{{ doc.category_name }}</el-tag>
        <el-tag size="small" type="info" v-if="doc.source_name">{{ doc.source_name }}</el-tag>
        <el-tag size="small" type="warning" v-if="doc.org_name">{{ doc.org_name }}</el-tag>
      </div>

      <div class="detail-date" v-if="doc.create_date">
        日期：{{ doc.create_date }}
      </div>

      <el-divider />

      <div class="detail-content" v-if="doc.content">
        <pre style="white-space: pre-wrap; font-family: inherit; line-height: 1.8">{{ doc.content }}</pre>
      </div>

      <el-divider v-if="doc.authors?.length" />

      <div class="detail-authors" v-if="doc.authors?.length">
        <h4>作者</h4>
        <div v-for="a in doc.authors" :key="a.author_id" class="author-item">
          {{ a.author_name }} <span v-if="a.position">（{{ a.position }}）</span>
        </div>
      </div>

      <el-divider />

      <!-- Comments Section -->
      <div class="comments-section">
        <h4>评论 ({{ commentTotal }})</h4>
        <div class="comment-input-row">
          <el-input
            v-model="newComment"
            type="textarea"
            :rows="2"
            maxlength="50000"
            show-word-limit
            placeholder="添加评论..."
            @keydown.enter.ctrl="submitComment"
          />
          <el-button type="primary" @click="submitComment" :loading="commentSubmitting" style="margin-top: 8px">
            提交 (Ctrl+Enter)
          </el-button>
        </div>
        <div v-if="comments.length > 0" class="comment-list">
          <div v-for="c in comments" :key="c.comment_id" class="comment-item">
            <div class="comment-meta">
              <span class="comment-time">{{ c.created_at?.replace('T', ' ').substring(0, 19) }}</span>
            </div>
            <p class="comment-content">{{ c.content }}</p>
          </div>
        </div>
        <el-empty v-else description="暂无评论" :image-size="60" />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getDocument } from '@/api/documents'
import { listComments } from '@/api/comments'
import { enqueueComment } from '@/utils/commentQueue'
import type { DocumentDetail } from '@/types/document'
import type { CommentItem } from '@/types/comment'

const router = useRouter()
const route = useRoute()
const loading = ref(false)
const doc = ref<DocumentDetail | null>(null)

// Comments state
const comments = ref<CommentItem[]>([])
const commentTotal = ref(0)
const newComment = ref('')
const commentSubmitting = ref(false)

async function loadComments() {
  const id = Number(route.params.id)
  if (!id) return
  try {
    const res = await listComments(id, { page: 1, page_size: 100 })
    comments.value = res.data.data
    commentTotal.value = res.data.meta?.total ?? 0
  } catch {
    // handled by interceptor
  }
}

function submitComment() {
  const content = newComment.value.trim()
  if (!content) return
  const docId = Number(route.params.id)
  commentSubmitting.value = true
  enqueueComment(docId, { content })
  // Optimistic UI update
  comments.value.unshift({
    comment_id: Date.now(), // temporary ID
    document_id: docId,
    content,
    created_at: new Date().toISOString(),
  })
  commentTotal.value++
  newComment.value = ''
  commentSubmitting.value = false
  ElMessage.success('评论已提交')
}

onMounted(async () => {
  const id = Number(route.params.id)
  if (!id) return
  loading.value = true
  try {
    const res = await getDocument(id)
    doc.value = res.data.data
  } catch {
    // handled by interceptor
  } finally {
    loading.value = false
  }
  await loadComments()
})
</script>

<style scoped>
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.detail-header h2 {
  margin: 0;
  font-size: 20px;
}

.detail-meta {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.detail-date {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}

.detail-content {
  font-size: 15px;
  color: #303133;
}

.detail-authors h4 {
  margin: 0 0 8px 0;
}

.author-item {
  padding: 4px 0;
  font-size: 14px;
}

.comments-section h4 {
  margin: 0 0 12px 0;
}

.comment-input-row {
  margin-bottom: 16px;
}

.comment-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.comment-item {
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.comment-meta {
  margin-bottom: 4px;
}

.comment-time {
  font-size: 12px;
  color: #909399;
}

.comment-content {
  margin: 0;
  font-size: 14px;
  color: #303133;
  line-height: 1.6;
}
</style>
