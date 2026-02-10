<script setup lang="ts">
import { ref } from 'vue'

const loading = ref(false)
</script>

<template>
  <div class="feedback-page">
    <h1 class="page-title">学习反馈</h1>

    <el-card v-loading="loading">
      <el-empty description="暂无学习反馈" />
    </el-card>
  </div>
</template>

<style scoped>
.feedback-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  color: #333;
  margin-bottom: 24px;
}
</style>
