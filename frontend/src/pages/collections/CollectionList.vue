<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="flex justify-between items-center">
          <span>收藏管理</span>
          <el-button type="primary" size="small" @click="showCreateDialog = true">新建收藏</el-button>
        </div>
      </template>

      <div v-loading="loading">
        <div v-if="items.length === 0">
          <el-empty description="暂无收藏" />
        </div>
        <div v-else class="collection-grid">
          <el-card v-for="col in items" :key="col.collection_id" shadow="hover" class="collection-card" @click="router.push(`/collections/${col.collection_id}`)">
            <div class="collection-info">
              <span class="collection-name">{{ col.collection_name }}</span>
              <el-tag type="primary">{{ col.doc_count }} 篇</el-tag>
            </div>
          </el-card>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showCreateDialog" title="新建收藏" width="400px">
      <el-form @submit.prevent="handleCreate">
        <el-form-item label="名称">
          <el-input v-model="newName" placeholder="收藏名称" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="creating">确定</el-button>
          <el-button @click="showCreateDialog = false">取消</el-button>
        </el-form-item>
      </el-form>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listCollections, createCollection } from '@/api/collections'
import type { CollectionItem } from '@/types/collection'

const router = useRouter()
const items = ref<CollectionItem[]>([])
const loading = ref(false)
const showCreateDialog = ref(false)
const newName = ref('')
const creating = ref(false)

async function fetchData() {
  loading.value = true
  try {
    const res = await listCollections()
    items.value = res.data.data
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!newName.value.trim()) return
  creating.value = true
  try {
    await createCollection(newName.value.trim())
    ElMessage.success('创建成功')
    showCreateDialog.value = false
    newName.value = ''
    fetchData()
  } finally {
    creating.value = false
  }
}

onMounted(fetchData)
</script>

<style scoped>
.collection-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.collection-card {
  cursor: pointer;
  transition: transform 0.2s;
}

.collection-card:hover {
  transform: translateY(-2px);
}

.collection-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.collection-name {
  font-weight: 600;
  font-size: 15px;
}
</style>
