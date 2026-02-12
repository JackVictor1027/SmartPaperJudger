<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { studentApi } from '@/api/modules/student'
import type { FeedbackRecord } from '@/types'

const records = ref<FeedbackRecord[]>([])
const loading = ref(false)
const downloading = ref<number | null>(null)

// 获取反馈记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    const response = await studentApi.getFeedbackRecords()
    records.value = response.data
  } catch (error) {
    ElMessage.error('获取反馈记录失败')
  } finally {
    loading.value = false
  }
}

// 格式化时间
const formatTime = (time: string) => {
  const date = new Date(time)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
}

// 获取状态文本
const getStatusText = (record: FeedbackRecord) => {
  return record.has_feedback ? '可下载' : '未生成'
}

// 获取状态颜色
const getStatusColor = (record: FeedbackRecord) => {
  return record.has_feedback ? '#67c23a' : '#909399'
}

// 下载PDF
const downloadPdf = async (record: FeedbackRecord) => {
  if (!record.has_feedback) {
    ElMessage.warning('反馈报告尚未生成')
    return
  }
  downloading.value = record.id
  try {
    const response = await studentApi.downloadFeedbackPdf(record.exam_id)
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.download = `学习反馈_${record.exam_title}.pdf`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch (error) {
    ElMessage.error('下载失败')
  } finally {
    downloading.value = null
  }
}

onMounted(() => {
  fetchRecords()
})
</script>

<template>
  <div class="feedback-view">
    <!-- 页面标题区域 -->
    <div class="page-header">
      <h2 class="page-title">个性化学习反馈</h2>
    </div>

    <!-- 反馈记录表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        v-loading="loading"
        :data="records"
        stripe
        class="records-table"
        :empty-text="'暂无反馈记录'"
      >
        <el-table-column prop="exam_title" label="考试名称" min-width="150" />
        <el-table-column prop="exam_subject" label="考试科目" width="120">
          <template #default="{ row }">
            {{ row.exam_subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="考试时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.exam_time) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span
              class="status-text"
              :style="{ color: getStatusColor(row) }"
            >
              {{ getStatusText(row) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              :icon="Download"
              :disabled="!row.has_feedback || downloading === row.id"
              :loading="downloading === row.id"
              @click="downloadPdf(row)"
            >
              {{ downloading === row.id ? '下载中...' : '下载PDF' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.feedback-view {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #333333;
  margin: 0;
}

.table-card {
  flex: 1;
  border-radius: 4px;
}

.table-card :deep(.el-card__body) {
  padding: 0;
  height: 100%;
}

.records-table {
  width: 100%;
}

.records-table :deep(.el-table__header-wrapper) {
  background: #fafafa;
}

.records-table :deep(.el-table__header th) {
  background: #fafafa;
  color: #333333;
  font-weight: 600;
  font-size: 14px;
  border-bottom: 1px solid #e0e0e0;
}

.records-table :deep(.el-table__body td) {
  color: #333333;
  font-size: 14px;
  border-bottom: 1px solid #f0f0f0;
}

.records-table :deep(.el-table__row:hover) {
  background: #f5f8ff;
}

.records-table :deep(.el-table__row) {
  cursor: pointer;
}

.status-text {
  font-size: 14px;
  font-weight: 500;
}

/* 自定义滚动条 */
.records-table :deep(.el-table__body-wrapper) {
  scrollbar-width: thin;
  scrollbar-color: #dcdfe6 transparent;
}

.records-table :deep(.el-table__body-wrapper)::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.records-table :deep(.el-table__body-wrapper)::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.records-table :deep(.el-table__body-wrapper)::-webkit-scrollbar-track {
  background: transparent;
}
</style>