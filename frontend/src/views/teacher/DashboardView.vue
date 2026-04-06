<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { teacherApi } from '@/api'
import type { Exam } from '@/types'
import {
  Document,
  User,
  Checked,
  Clock,
  TrendCharts,
  ArrowRight
} from '@element-plus/icons-vue'

const stats = ref([
  { title: '考试总数', value: 0, icon: Document, color: '#409eff' },
  { title: '学生人数', value: 0, icon: User, color: '#67c23a' },
  { title: '已批改试卷', value: 0, icon: Checked, color: '#e6a23c' },
  { title: '待批改试卷', value: 0, icon: Clock, color: '#f56c6c' }
])

const recentExams = ref<Exam[]>([])
const loading = ref(false)

const fetchDashboardData = async () => {
  loading.value = true
  try {
    // 并发获取统计数据和最近考试
    const [statsResponse, examsResponse] = await Promise.all([
      teacherApi.getDashboardStats(),
      teacherApi.getExams({ page: 1, page_size: 5 })
    ])

    // 更新统计数据
    stats.value[0].value = statsResponse.total_exams
    stats.value[1].value = statsResponse.total_students
    stats.value[2].value = statsResponse.graded_papers
    stats.value[3].value = statsResponse.pending_papers

    // 更新最近考试
    recentExams.value = examsResponse.items || []
  } catch (error) {
    console.error('获取数据失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchDashboardData()
})
</script>

<template>
  <div class="dashboard">
    <h1 class="page-title">教师控制台</h1>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col v-for="stat in stats" :key="stat.title" :span="6">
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

    <!-- 最近考试 -->
    <el-card shadow="hover" class="recent-exams-card">
      <template #header>
        <div class="card-header">
          <span class="card-title">最近考试</span>
          <el-button type="primary" :icon="ArrowRight" @click="$router.push('/teacher/exams')">
            查看全部
          </el-button>
        </div>
      </template>

      <el-table v-loading="loading" :data="recentExams" stripe>
        <el-table-column prop="title" label="考试名称" >
          <template #default="{ row }">
            {{row.exam_name}}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ new Date(row.start_time).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="end_time" label="结束时间" width="180">
          <template #default="{ row }">
            {{ new Date(row.end_time).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="total_points" label="总分" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'published' ? 'success' : 'info'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="$router.push(`/teacher/exams/${row.id}`)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 快捷操作 -->
    <el-row :gutter="20" class="quick-actions">
      <el-col :span="12">
        <el-card shadow="hover" class="action-card" @click="$router.push('/teacher/exams/create')">
          <div class="action-content">
            <el-icon :size="48" color="#409eff"><Document /></el-icon>
            <div>
              <h3>创建考试</h3>
              <p>创建新的在线考试</p>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover" class="action-card" @click="$router.push('/teacher/analytics')">
          <div class="action-content">
            <el-icon :size="48" color="#67c23a"><TrendCharts /></el-icon>
            <div>
              <h3>数据分析</h3>
              <p>查看学生成绩统计</p>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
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

.recent-exams-card {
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

.quick-actions {
  margin-top: 24px;
}

.action-card {
  cursor: pointer;
  transition: all 0.2s;
}

.action-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.action-content {
  display: flex;
  align-items: center;
  gap: 20px;
}

.action-content h3 {
  font-size: 18px;
  color: #333;
  margin: 0 0 4px 0;
}

.action-content p {
  font-size: 14px;
  color: #999;
  margin: 0;
}
</style>
