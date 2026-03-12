<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { studentApi } from '@/api/modules/student'
import type { ExamRecordWithDetails } from '@/types'

const router = useRouter()

const records = ref<ExamRecordWithDetails[]>([])
const loading = ref(false)

// 获取考试记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    const response = await studentApi.getExamRecords()
    records.value = response
  } catch (error) {
    ElMessage.error('获取考试记录失败')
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

// 格式化时长
const formatDuration = (minutes: number) => {
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (hours > 0) {
    return `${hours}小时`
  }
  return `${mins}分钟`
}

// 获取成绩颜色（≥90绿色，80-89黄色，<80红色）
const getScoreColor = (score: number | undefined, totalPoints: number) => {
  if (score === undefined) {
    return '#909399'
  }
  const percentage = (score / totalPoints) * 100
  if (percentage >= 90) {
    return '#28A745'
  }
  if (percentage >= 80) {
    return '#FFC107'
  }
  return '#DC3545'
}

// 查阅试卷
const viewExamDetail = (record: ExamRecordWithDetails) => {
  router.push(`/student/results/${record.exam_id}`)
}

// 是否可以查看试卷
const canViewExam = (record: ExamRecordWithDetails) => {
  return record.score !== undefined && record.paper_status === 'graded' && record.status === 'finished'
}

// 计算总分占比
const getScoreDisplay = (record: ExamRecordWithDetails) => {
  // 只有当答卷状态为graded且考试状态为finished时才显示分数
  if (record.paper_status === 'graded' && record.status === 'finished' && record.score !== undefined) {
    return `${record.score}/${record.exam_total_points}`
  }
  // 非graded状态的答卷显示"阅卷中"
  return '阅卷中'
}

onMounted(() => {
  fetchRecords()
})
</script>

<template>
  <div class="results-view">
    <!-- 页面标题区域 -->
    <div class="page-header">
      <h2 class="page-title">考试记录与成绩</h2>
    </div>

    <!-- 考试记录表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        v-loading="loading"
        :data="records"
        stripe
        class="records-table"
        :empty-text="'暂无考试记录'"
      >
        <el-table-column prop="exam_title" label="考试名称" min-width="150" />
        <el-table-column prop="exam_subject" label="考试科目" width="120">
          <template #default="{ row }">
            {{ row.exam_subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="考试开始时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.exam_start_time) }}
          </template>
        </el-table-column>
        <el-table-column label="考试时限" width="100">
          <template #default="{ row }">
            {{ formatDuration(row.exam_duration) }}
          </template>
        </el-table-column>
        <el-table-column label="成绩" width="120">
          <template #default="{ row }">
            <span
              class="score-text"
              :style="{ color: getScoreColor(row.score, row.exam_total_points) }"
            >
              {{ getScoreDisplay(row) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="canViewExam(row)"
              type="primary"
              size="small"
              @click="viewExamDetail(row)"
            >
              查阅试卷
            </el-button>
            <span v-else class="disabled-action">不可查阅</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.results-view {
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
  background: #E6F7FF;
}

.records-table :deep(.el-table__header th) {
  background: #E6F7FF;
  color: #333333;
  font-weight: 600;
  font-size: 14px;
  border-bottom: 1px solid #DDDDDD;
}

.records-table :deep(.el-table__body td) {
  color: #333333;
  font-size: 14px;
  border-bottom: 1px solid #DDDDDD;
}

.records-table :deep(.el-table__row:hover) {
  background: #F5F5F5;
}

.records-table :deep(.el-table__row) {
  cursor: pointer;
}

.score-text {
  font-size: 14px;
  font-weight: 500;
}

.disabled-action {
  color: #c0c4cc;
  font-size: 14px;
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
