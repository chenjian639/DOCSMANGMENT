<template>
  <div class="document-form-page">
    <el-card shadow="never">
      <template #header>
        <div class="form-header">
          <span>{{ isEdit ? '编辑文书' : '新增文书' }}</span>
          <el-button text @click="router.back()">返回</el-button>
        </div>
      </template>

      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" @submit.prevent="handleSubmit">
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" maxlength="500" show-word-limit />
        </el-form-item>

        <el-form-item label="内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="8" maxlength="1000000" show-word-limit />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="收藏" prop="collection_id">
              <el-select v-model="form.collection_id" placeholder="选择收藏" filterable allow-create clearable style="width: 100%">
                <el-option v-for="c in collections" :key="c.collection_id" :label="c.collection_name" :value="c.collection_id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="类别" prop="category_id">
              <el-select v-model="form.category_id" placeholder="选择类别" filterable allow-create clearable style="width: 100%">
                <el-option v-for="c in categories" :key="c.category_id" :label="c.category_name" :value="c.category_id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="来源">
              <el-select v-model="form.source_id" placeholder="选择来源" filterable allow-create clearable style="width: 100%">
                <el-option v-for="s in sources" :key="s.source_id" :label="s.source_name" :value="s.source_id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="日期">
              <el-date-picker v-model="form.create_date" type="date" placeholder="选择日期" style="width: 100%" value-format="YYYY-MM-DD" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="机构">
          <el-row :gutter="10" style="width: 100%">
            <el-col :span="8">
              <el-input v-model="orgName" placeholder="机构名称" />
            </el-col>
            <el-col :span="8">
              <el-input v-model="orgAddress" placeholder="地址" />
            </el-col>
            <el-col :span="8">
              <el-input v-model="orgPhone" placeholder="电话" />
            </el-col>
          </el-row>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="submitting">
            {{ isEdit ? '保存修改' : '提交' }}
          </el-button>
          <el-button @click="router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { FormInstance } from 'element-plus'
import { createDocument, updateDocument, getDocument } from '@/api/documents'
import { listCollections } from '@/api/collections'
import { listCategories } from '@/api/categories'
import { listSources } from '@/api/sources'
import type { CollectionItem } from '@/types/collection'
import type { CategoryItem } from '@/types/category'

const router = useRouter()
const route = useRoute()
const formRef = ref<FormInstance>()
const submitting = ref(false)
const collections = ref<CollectionItem[]>([])
const categories = ref<CategoryItem[]>([])
const sources = ref<any[]>([])

const isEdit = computed(() => !!route.params.id)
const documentId = computed(() => Number(route.params.id))

const form = reactive({
  title: '',
  content: '',
  collection_id: undefined as number | undefined,
  category_id: undefined as number | undefined,
  source_id: undefined as number | undefined,
  create_date: undefined as string | undefined,
})

const orgName = ref('')
const orgAddress = ref('')
const orgPhone = ref('')
const docVersion = ref(0)

const rules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  collection_id: [{ required: true, message: '请选择收藏', trigger: 'change' }],
}

async function loadOptions() {
  try {
    const [colRes, catRes, srcRes] = await Promise.all([
      listCollections(),
      listCategories(),
      listSources(),
    ])
    collections.value = colRes.data.data
    categories.value = catRes.data.data
    sources.value = srcRes.data.data
  } catch {
    // handled by interceptor
  }
}

async function loadDocument() {
  if (!isEdit.value || !documentId.value) return
  try {
    const res = await getDocument(documentId.value)
    const doc = res.data.data
    form.title = doc.title
    form.content = doc.content || ''
    form.collection_id = doc.collection_id
    form.create_date = doc.create_date
    docVersion.value = doc.version ?? 0
    if (doc.category_name) {
      const cat = categories.value.find(c => c.category_name === doc.category_name)
      form.category_id = cat?.category_id
    }
  } catch {
    ElMessage.error('加载文书失败')
    router.back()
  }
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const data: any = { ...form }
    if (orgName.value) {
      data.org_name = orgName.value
      data.org_address = orgAddress.value || undefined
      data.org_phone = orgPhone.value || undefined
    }

    if (isEdit.value) {
      data.version = docVersion.value
      await updateDocument(documentId.value, data)
      ElMessage.success('修改成功')
    } else {
      await createDocument(data)
      ElMessage.success('创建成功')
    }
    router.push('/')
  } catch {
    // handled by interceptor
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  await loadOptions()
  if (isEdit.value) {
    await loadDocument()
  }
})
</script>

<style scoped>
.document-form-page {
  max-width: 900px;
}

.form-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
}
</style>
