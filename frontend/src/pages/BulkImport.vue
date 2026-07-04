<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <span>批量导入</span>
      </template>

      <div class="import-content">
        <el-upload
          drag
          :auto-upload="false"
          :on-change="handleFileChange"
          :limit="1"
          accept=".xlsx,.xls,.csv,.json"
        >
          <el-icon class="el-icon--upload" :size="48"><Upload /></el-icon>
          <div class="el-upload__text">
            将文件拖到此处，或<em>点击选择</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              支持 .xlsx, .xls, .csv, .json 格式
            </div>
          </template>
        </el-upload>

        <div class="import-actions" v-if="selectedFile">
          <p>已选择：{{ selectedFile.name }}</p>
          <el-button type="primary" :loading="importing" @click="handleImport">开始导入</el-button>
        </div>

        <div v-if="result" class="import-result">
          <el-alert
            :title="result.success ? '导入成功' : '导入失败'"
            :type="result.success ? 'success' : 'error'"
            show-icon
          />
          <pre v-if="result.output" class="import-output">{{ result.output }}</pre>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import axios from 'axios'

const selectedFile = ref<File | null>(null)
const importing = ref(false)
const result = ref<{ success: boolean; output?: string } | null>(null)

function handleFileChange(uploadFile: any) {
  selectedFile.value = uploadFile.raw
  result.value = null
}

async function handleImport() {
  if (!selectedFile.value) return
  importing.value = true
  result.value = null
  try {
    const form = new FormData()
    form.append('file', selectedFile.value)
    const res = await axios.post('/api/v1/bulk-import', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    result.value = res.data.data
    if (res.data.data.success) {
      ElMessage.success('导入成功')
    } else {
      ElMessage.error('导入失败')
    }
  } catch {
    ElMessage.error('导入请求失败')
  } finally {
    importing.value = false
  }
}
</script>

<style scoped>
.import-content {
  padding: 20px;
}

.import-actions {
  margin-top: 20px;
  text-align: center;
}

.import-result {
  margin-top: 20px;
}

.import-output {
  margin-top: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
}
</style>
