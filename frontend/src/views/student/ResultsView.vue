<script setup lang="ts">
import { ref } from 'vue'

const loading = ref(false)
</script>

<template>
  <div class="results-page">
    <h1 class="page-title">考试结果</h1>

    <el-card v-loading="loading">
      <el-empty description="暂无考试记录" />
    </el-card>
  </div>
</template>

<style scoped>
.results-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-title {
  font-size: 24px;
  color: #333;
  margin-bottom: 24px;
}
</style>
