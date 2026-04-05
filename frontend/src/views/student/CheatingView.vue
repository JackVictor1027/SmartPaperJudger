<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Warning, View } from '@element-plus/icons-vue'
import { studentApi } from '@/api/modules/student'
import type { CheatingRecord } from '@/types'

const records = ref<CheatingRecord[]>([])
const loading = ref(false)
const appealDialogVisible = ref(false)
const currentRecord = ref<CheatingRecord | null>(null)
const appealReason = ref('')
const submitting = ref(false)

// 获取作弊记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    const response = await studentApi.getCheatingRecords()
    records.value = response.data
  } catch (error) {
    ElMessage.error('获取作弊记录失败')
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

// 获取申诉状态文本
const getAppealStatusText = (record: CheatingRecord) => {
  if (!record.appealed) {
    return '未申诉'
  }
  if (!record.appeal_status) {
    return '申诉中'
  }
  const statusMap: Record<string, string> = {
    pending: '申诉中',
    approved: '申诉成功',
    rejected: '申诉被驳回'
  }
  return statusMap[record.appeal_status] || '未知'
}

// 获取申诉状态颜色
const getAppealStatusColor = (record: CheatingRecord) => {
  if (!record.appealed) {
    return '#909399'
  }
  if (!record.appeal_status || record.appeal_status === 'pending') {
    return '#e6a23c'
  }
  if (record.appeal_status === 'approved') {
    return '#67c23a'
  }
  return '#f56c6c'
}

// 获取申诉状态类型
const getAppealStatusType = (record: CheatingRecord) => {
  if (!record.appealed) {
    return 'info'
  }
  if (!record.appeal_status || record.appeal_status === 'pending') {
    return 'warning'
  }
  if (record.appeal_status === 'approved') {
    return 'success'
  }
  return 'danger'
}

// 查看证据
const viewEvidence = (record: CheatingRecord) => {
  if (record.evidence) {
    window.open(record.evidence, '_blank')
  } else {
    ElMessage.info('暂无证据')
  }
}

// 打开申诉对话框
const openAppealDialog = (record: CheatingRecord) => {
  if (record.appealed) {
    ElMessage.info('您已经提交过申诉，请等待处理结果')
    return
  }
  currentRecord.value = record
  appealReason.value = ''
  appealDialogVisible.value = true
}

// 提交申诉
const submitAppeal = async () => {
  if (!currentRecord.value) return
  if (!appealReason.value.trim()) {
    ElMessage.warning('请输入申诉理由')
    return
  }
  submitting.value = true
  try {
    await studentApi.submitAppeal(currentRecord.value.id, appealReason.value)
    ElMessage.success('申诉提交成功')
    appealDialogVisible.value = false
    // 刷新列表
    await fetchRecords()
  } catch (error) {
    ElMessage.error('申诉提交失败')
  } finally {
    submitting.value = false
  }
}

// 是否可以申诉
const canAppeal = (record: CheatingRecord) => {
  return !record.appealed
}

onMounted(() => {
  fetchRecords()
})
</script>

<template>
  <div class="cheating-view">
    <!-- 页面标题区域 -->
    <div class="page-header">
      <h2 class="page-title">作弊记录与处罚</h2>
    </div>

    <!-- 作弊记录表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        v-loading="loading"
        :data="records"
        stripe
        class="records-table"
        :empty-text="'暂无作弊记录'"
      >
        <el-table-column prop="exam_title" label="考试名称" min-width="150" />
        <el-table-column prop="type" label="作弊类型" width="150" />
        <el-table-column prop="description" label="作弊描述" width="150" >

        </el-table-column>
        <el-table-column label="检测时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.detected_at) }}
          </template>
        </el-table-column>
        <el-table-column label="申诉状态" width="120">
          <template #default="{ row }">
            <el-tag :type="getAppealStatusType(row)" size="small">
              {{ getAppealStatusText(row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button
                type="primary"
                size="small"
                :icon="View"
                @click="viewEvidence(row)"
              >
                查看证据
              </el-button>
              <el-button
                v-if="canAppeal(row)"
                type="warning"
                size="small"
                @click="openAppealDialog(row)"
              >
                提交申诉
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 申诉对话框 -->
    <el-dialog
      v-model="appealDialogVisible"
      title="提交申诉"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form @submit.prevent="submitAppeal">
        <el-form-item label="作弊记录">
          <el-input
            :value="currentRecord?.description"
            disabled
            type="textarea"
            :rows="3"
          />
        </el-form-item>
        <el-form-item label="申诉理由" required>
          <el-input
            v-model="appealReason"
            type="textarea"
            :rows="4"
            placeholder="请输入您的申诉理由..."
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="appealDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="submitting"
          @click="submitAppeal"
        >
          提交申诉
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.cheating-view {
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

.action-buttons {
  display: flex;
  gap: 8px;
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
