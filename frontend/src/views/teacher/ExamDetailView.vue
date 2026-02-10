<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)

onMounted(() => {
  // TODO: 获取考试详情
  console.log('考试ID:', examId.value)
})
</script>

<template>
  <div class="exam-detail-page">
    <div class="page-header">
      <el-button @click="router.back()">返回</el-button>
      <h1>考试详情</h1>
      <el-button type="primary" @click="router.push(`/teacher/exams/${examId}/grading`)">
        开始阅卷
      </el-button>
    </div>

    <el-card v-loading="loading">
      <el-empty description="考试详情开发中..." />
    </el-card>
  </div>
</template>

<style scoped>
.exam-detail-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  color: #333;
  margin: 0;
}
</style>
