<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Download, Document, View, Loading } from '@element-plus/icons-vue'
import { studentApi } from '@/api/modules/student'
import type { FeedbackRecord } from '@/types'

const records = ref<FeedbackRecord[]>([])
const loading = ref(false)
const downloading = ref<string | null>(null)
const generating = ref<string | null>(null)
const previewing = ref<string | null>(null)
const previewDialogVisible = ref(false)
const previewUrl = ref('')

// 获取反馈记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    const response = await studentApi.getFeedbackRecords()
    records.value = response.data || []
  } catch (error) {
    ElMessage.error('获取反馈记录失败')
  } finally {
    loading.value = false
  }
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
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

// 生成反馈
const generateFeedback = async (record: FeedbackRecord) => {
  try {
    await ElMessageBox.confirm(
      `确定要生成「${record.exam_title}」的个性化学习反馈吗？`,
      '生成反馈',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'info' }
    )
  } catch {
    return
  }

  generating.value = record.exam_id
  try {
    await studentApi.generateFeedback(record.exam_id)
    ElMessage.success('个性化学习反馈已成功生成')
    // 刷新列表
    await fetchRecords()
  } catch (error: any) {
    const msg = error?.response?.data?.detail || '生成反馈失败'
    ElMessage.error(msg)
  } finally {
    generating.value = null
  }
}

// 下载PDF
const downloadPdf = async (record: FeedbackRecord) => {
  if (!record.has_feedback) {
    ElMessage.warning('反馈报告尚未生成，请先点击生成反馈')
    return
  }
  downloading.value = record.exam_id
  try {
    const response = await studentApi.downloadFeedbackPdf(record.exam_id)
    // 响应拦截器返回 response.data，对于 blob 响应类型，response.data 已经是 Blob 对象
    const blob = response instanceof Blob ? response : new Blob([response], { type: 'application/pdf' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `学习反馈_${record.exam_title}.pdf`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch (error) {
    // 错误已在响应拦截器中处理
  } finally {
    downloading.value = null
  }
}

// 预览PDF
const previewPdf = async (record: FeedbackRecord) => {
  if (!record.has_feedback) {
    ElMessage.warning('反馈报告尚未生成，请先点击生成反馈')
    return
  }
  previewing.value = record.exam_id
  try {
    const response = await studentApi.downloadFeedbackPdf(record.exam_id)
    // 响应拦截器返回 response.data，对于 blob 响应类型，response.data 已经是 Blob 对象
    const blob = response instanceof Blob ? response : new Blob([response], { type: 'application/pdf' })
    previewUrl.value = window.URL.createObjectURL(blob)
    previewDialogVisible.value = true
  } catch (error) {
    // 错误已在响应拦截器中处理
  } finally {
    previewing.value = null
  }
}

// 关闭预览对话框
const closePreview = () => {
  previewDialogVisible.value = false
  if (previewUrl.value) {
    window.URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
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
        :empty-text="'暂无反馈记录（完成阅卷的考试将会出现在这里）'"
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
        <el-table-column label="反馈状态" width="100">
          <template #default="{ row }">
            <span
              class="status-text"
              :style="{ color: getStatusColor(row) }"
            >
              {{ getStatusText(row) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.has_feedback"
              type="success"
              size="small"
              :icon="Document"
              :loading="generating === row.exam_id"
              :disabled="generating === row.exam_id"
              @click="generateFeedback(row)"
            >
              {{ generating === row.exam_id ? '生成中...' : '生成反馈' }}
            </el-button>
            <template v-if="row.has_feedback">
              <el-button
                type="info"
                size="small"
                :icon="View"
                :disabled="previewing === row.exam_id"
                :loading="previewing === row.exam_id"
                @click="previewPdf(row)"
              >
                {{ previewing === row.exam_id ? '加载中...' : '预览' }}
              </el-button>
              <el-button
                type="primary"
                size="small"
                :icon="Download"
                :disabled="downloading === row.exam_id"
                :loading="downloading === row.exam_id"
                @click="downloadPdf(row)"
              >
                {{ downloading === row.exam_id ? '下载中...' : '下载PDF' }}
              </el-button>
              <el-button
                type="success"
                size="small"
                :icon="Document"
                :loading="generating === row.exam_id"
                :disabled="generating === row.exam_id"
                @click="generateFeedback(row)"
              >
                重新生成
              </el-button>
            </template>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- PDF预览对话框 -->
    <el-dialog
      v-model="previewDialogVisible"
      title="个性化学习反馈预览"
      width="80%"
      top="5vh"
      @close="closePreview"
    >
      <div v-if="previewUrl" class="pdf-preview-container">
        <iframe :src="previewUrl" class="pdf-iframe"></iframe>
      </div>
      <div v-else class="loading-container">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>加载中...</span>
      </div>
    </el-dialog>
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

/* PDF 预览样式 */
.pdf-preview-container {
  width: 100%;
  height: 70vh;
  display: flex;
  justify-content: center;
  align-items: center;
}

.pdf-iframe {
  width: 100%;
  height: 100%;
  border: none;
  border-radius: 4px;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #909399;
  font-size: 14px;
  gap: 12px;
}

.loading-container .el-icon {
  font-size: 32px;
}
</style>
