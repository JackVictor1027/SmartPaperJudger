<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { studentApi } from '@/api'
import type { Exam, ExamRecordWithDetails } from '@/types'
import { Document, Checked, TrendCharts } from '@element-plus/icons-vue'

const stats = ref([
  { title: '可参加考试', value: 0, icon: Document, color: '#409eff' },
  { title: '已完成考试', value: 0, icon: Checked, color: '#67c23a' },
  { title: '平均分', value: 0, icon: TrendCharts, color: '#e6a23c' }
])

const availableExams = ref<Exam[]>([])
const loading = ref(false)
const currentTime = ref(Date.now())

// 考试状态类型
type ExamTimeStatus = 'not-started' | 'ongoing' | 'finished'

// 计算考试时间状态
const getExamTimeStatus = (exam: Exam): ExamTimeStatus => {
  const now = currentTime.value
  const startTime = new Date(exam.start_time).getTime()
  const endTime = new Date(exam.end_time).getTime()

  if (now < startTime) {
    return 'not-started'
  } else if (now >= startTime && now < endTime) {
    return 'ongoing'
  } else {
    return 'finished'
  }
}

// 获取考试状态显示信息
const getExamStatusDisplay = (exam: Exam) => {
  const status = getExamTimeStatus(exam)
  switch (status) {
    case 'not-started':
      return { text: '未开始', type: 'info' as const, clickable: false }
    case 'ongoing':
      return { text: '参加考试', type: 'primary' as const, clickable: true }
    case 'finished':
      return { text: '已结束', type: 'info' as const, clickable: false }
  }
}

const fetchDashboardData = async () => {
  loading.value = true
  try {
    // 获取可参加的考试
    availableExams.value = await studentApi.getAvailableExams()
    stats.value[0].value = availableExams.value.length

    // 获取考试记录（用于统计已完成考试和平均分）
    const examRecords = await studentApi.getExamRecords()

    // 统计已完成考试：已提交考卷的考试（有submitted_at）
    const completedExams = examRecords.filter(record => record.submitted_at)
    stats.value[1].value = completedExams.length

    // 计算平均分：所有已阅卷、有分数的考试
    const recordsWithScore = examRecords.filter(record => record.score !== undefined && record.score !== null)
    if (recordsWithScore.length > 0) {
      const totalScore = recordsWithScore.reduce((sum, record) => sum + (record.score || 0), 0)
      stats.value[2].value = Math.round((totalScore / recordsWithScore.length) * 10) / 10 // 保留一位小数
    } else {
      stats.value[2].value = 0
    }
  } catch (error) {
    console.error('获取数据失败:', error)
  } finally {
    loading.value = false
  }
}

// 定时更新当前时间（每分钟更新一次）
const updateCurrentTime = () => {
  currentTime.value = Date.now()
}

onMounted(() => {
  fetchDashboardData()
  // 每分钟更新一次当前时间
  setInterval(updateCurrentTime, 60000)
})
</script>

<template>
  <div class="dashboard">
    <h1 class="page-title">学生控制台</h1>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col v-for="stat in stats" :key="stat.title" :span="8">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" :style="{ background: stat.color + '20', color: stat.color }">
              <el-icon :size="32"><component :is="stat.icon" /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stat.value }}</div>
              <div class="stat-title">{{ stat.title }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 可参加的考试 -->
    <el-card shadow="hover" class="exams-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">可参加的考试</span>
          <el-button type="primary" @click="$router.push('/student/exams')">
            查看全部
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="availableExams.slice(0, 5)" stripe>
        <el-table-column prop="title" label="考试名称" >
          <template #default="{ row }">
            {{ row.exam_name }}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ new Date(row.start_time).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="limit_time" label="时长(分钟)" width="120" />
        <el-table-column prop="total_points" label="总分" width="100" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <template v-if="getExamStatusDisplay(row).clickable">
              <el-button
                :type="getExamStatusDisplay(row).type"
                size="small"
                @click="$router.push(`/student/exams/${row.id}`)"
              >
                {{ getExamStatusDisplay(row).text }}
              </el-button>
            </template>
            <template v-else>
              <el-tag :type="getExamStatusDisplay(row).type" size="small">
                {{ getExamStatusDisplay(row).text }}
              </el-tag>
            </template>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.dashboard {
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  color: #333;
  margin-bottom: 24px;
}

.stats-row {
  margin-bottom: 24px;
}

.stat-card {
  cursor: pointer;
  transition: transform 0.2s;
}

.stat-card:hover {
  transform: translateY(-4px);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 64px;
  height: 64px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #333;
}

.stat-title {
  font-size: 14px;
  color: #999;
  margin-top: 4px;
}

.exams-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}
</style>
