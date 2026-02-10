<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)

onMounted(() => {
  console.log('阅卷考试ID:', examId.value)
})
</script>

<template>
  <div class="exam-grading-page">
    <div class="page-header">
      <el-button @click="router.back()">返回</el-button>
      <h1>阅卷</h1>
      <el-button type="primary">提交阅卷结果</el-button>
    </div>

    <el-card v-loading="loading">
      <el-empty description="阅卷功能开发中..." />
    </el-card>
  </div>
</template>

<style scoped>
.exam-grading-page {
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
