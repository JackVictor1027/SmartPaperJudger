<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { studentApi } from '@/api'
import type { Exam } from '@/types'

const exams = ref<Exam[]>([])
const loading = ref(false)

const fetchExams = async () => {
  loading.value = true
  try {
    exams.value = await studentApi.getAvailableExams()
  } catch (error) {
    console.error('获取考试列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleTakeExam = (exam: Exam) => {
  window.location.href = `/student/exams/${exam.id}`
}

onMounted(() => {
  fetchExams()
})
</script>

<template>
  <div class="exams-page">
    <h1 class="page-title">可参加的考试</h1>

    <el-card>
      <el-table v-loading="loading" :data="exams" stripe>
        <el-table-column prop="title" label="考试名称" min-width="200" />
        <el-table-column prop="description" label="描述" min-width="250" show-overflow-tooltip />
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
        <el-table-column prop="duration" label="时长(分钟)" width="120" />
        <el-table-column prop="total_points" label="总分" width="100" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="handleTakeExam(row)">
              参加考试
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.exams-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  color: #333;
  margin-bottom: 24px;
}
</style>
