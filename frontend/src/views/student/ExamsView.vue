<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { studentApi } from '@/api/modules/student'
import type { Exam } from '@/types'

const router = useRouter()

const exams = ref<Exam[]>([])
const loading = ref(false)

// 获取考试列表
const fetchExams = async () => {
  loading.value = true
  try {
    const response = await studentApi.getAvailableExams()
    exams.value = response.data
  } catch (error) {
    ElMessage.error('获取考试列表失败')
  } finally {
    loading.value = false
  }
}

// 开始考试
const handleStartExam = async (exam: Exam) => {
  try {
    await studentApi.startExam(exam.id)
    router.push(`/student/exams/${exam.id}`)
  } catch (error) {
    ElMessage.error('启动考试失败，请重试')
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

// 检查考试是否可用
const isExamAvailable = (exam: Exam) => {
  const now = new Date()
  const start = new Date(exam.start_time)
  const end = new Date(exam.end_time)
  return now >= start && now <= end && exam.status === 'published'
}

// 获取考试状态文本
const getExamStatusText = (exam: Exam) => {
  const now = new Date()
  const start = new Date(exam.start_time)
  const end = new Date(exam.end_time)

  if (exam.status !== 'published') {
    return '未发布'
  }
  if (now < start) {
    return '未开始'
  }
  if (now > end) {
    return '已结束'
  }
  return '进行中'
}

// 获取状态文本颜色
const getStatusColor = (exam: Exam) => {
  const status = getExamStatusText(exam)
  if (status === '进行中') {
    return '#1E90FF'
  }
  if (status === '已结束') {
    return '#909399'
  }
  return '#606266'
}

// 判断是否可以进入考试
const canEnterExam = (exam: Exam) => {
  return isExamAvailable(exam)
}

onMounted(() => {
  fetchExams()
})
</script>

<template>
  <div class="exams-view">
    <!-- 页面标题区域 -->
    <div class="page-header">
      <h2 class="page-title">现有考试</h2>
    </div>

    <!-- 考试列表表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        v-loading="loading"
        :data="exams"
        stripe
        class="exams-table"
        :empty-text="'暂无考试'"
      >
        <el-table-column prop="title" label="考试名称" min-width="150" />
        <el-table-column prop="subject" label="考试科目" width="120">
          <template #default="{ row }">
            {{ row.subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="考试开始时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.start_time) }}
          </template>
        </el-table-column>
        <el-table-column label="考试时限" width="100">
          <template #default="{ row }">
            {{ formatDuration(row.duration) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span class="status-text" :style="{ color: getStatusColor(row) }">
              {{ getExamStatusText(row) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-link
              v-if="canEnterExam(row)"
              type="primary"
              :underline="false"
              @click="handleStartExam(row)"
            >
              进入考试
            </el-link>
            <span v-else class="disabled-action">不可进入</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.exams-view {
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

.exams-table {
  width: 100%;
}

.exams-table :deep(.el-table__header-wrapper) {
  background: #fafafa;
}

.exams-table :deep(.el-table__header th) {
  background: #fafafa;
  color: #333333;
  font-weight: 600;
  font-size: 14px;
  border-bottom: 1px solid #e0e0e0;
}

.exams-table :deep(.el-table__body td) {
  color: #333333;
  font-size: 14px;
  border-bottom: 1px solid #f0f0f0;
}

.exams-table :deep(.el-table__row:hover) {
  background: #f5f8ff;
}

.exams-table :deep(.el-table__row) {
  cursor: pointer;
}

.status-text {
  font-size: 14px;
  font-weight: 500;
}

.disabled-action {
  color: #c0c4cc;
  font-size: 14px;
}

/* 自定义滚动条 */
.exams-table :deep(.el-table__body-wrapper) {
  scrollbar-width: thin;
  scrollbar-color: #dcdfe6 transparent;
}

.exams-table :deep(.el-table__body-wrapper)::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.exams-table :deep(.el-table__body-wrapper)::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.exams-table :deep(.el-table__body-wrapper)::-webkit-scrollbar-track {
  background: transparent;
}
</style>
