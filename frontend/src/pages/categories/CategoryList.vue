<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div class="flex justify-between items-center">
          <span>类别管理</span>
          <el-button type="primary" size="small" @click="showCreateDialog = true">新建类别</el-button>
        </div>
      </template>

      <div v-loading="loading">
        <div v-if="items.length === 0">
          <el-empty description="暂无类别" />
        </div>
        <div v-else class="category-grid">
          <el-card v-for="cat in items" :key="cat.category_id" shadow="hover" class="category-card" @click="router.push(`/categories/${cat.category_id}`)">
            <div class="category-info">
              <span class="category-name">{{ cat.category_name }}</span>
              <el-tag type="success">{{ cat.doc_count }} 篇</el-tag>
            </div>
          </el-card>
        </div>
      </div>
    </el-card>

    <el-dialog v-model="showCreateDialog" title="新建类别" width="400px">
      <el-form @submit.prevent="handleCreate">
        <el-form-item label="名称">
          <el-input v-model="newName" placeholder="类别名称" />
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
import { listCategories, createCategory } from '@/api/categories'
import type { CategoryItem } from '@/types/category'

const router = useRouter()
const items = ref<CategoryItem[]>([])
const loading = ref(false)
const showCreateDialog = ref(false)
const newName = ref('')
const creating = ref(false)

async function fetchData() {
  loading.value = true
  try {
    const res = await listCategories()
    items.value = res.data.data
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!newName.value.trim()) return
  creating.value = true
  try {
    await createCategory(newName.value.trim())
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
.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.category-card {
  cursor: pointer;
  transition: transform 0.2s;
}

.category-card:hover {
  transform: translateY(-2px);
}

.category-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.category-name {
  font-weight: 600;
  font-size: 15px;
}
</style>
