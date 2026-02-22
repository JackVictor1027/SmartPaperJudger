<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { studentApi } from '@/api'
import type { Exam } from '@/types'
import { Document, Checked, TrendCharts } from '@element-plus/icons-vue'

const stats = ref([
  { title: '可参加考试', value: 0, icon: Document, color: '#409eff' },
  { title: '已完成考试', value: 0, icon: Checked, color: '#67c23a' },
  { title: '平均分', value: 0, icon: TrendCharts, color: '#e6a23c' }
])

const availableExams = ref<Exam[]>([])
const loading = ref(false)

const fetchDashboardData = async () => {
  loading.value = true
  try {
    availableExams.value = await studentApi.getAvailableExams()
    stats.value[0].value = availableExams.value.length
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
        <el-table-column prop="duration" label="时长(分钟)" width="120" />
        <el-table-column prop="total_points" label="总分" width="100" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              @click="$router.push(`/student/exams/${row.id}`)"
            >
              参加考试
            </el-button>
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
