<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const examForm = ref({
  title: '',
  description: '',
  start_time: '',
  end_time: '',
  duration: 60,
  total_points: 100
})

const handleSubmit = () => {
  // TODO: 实现创建考试逻辑
  console.log('创建考试:', examForm.value)
  router.push('/teacher/exams')
}
</script>

<template>
  <div class="exam-create-page">
    <div class="page-header">
      <h1>创建考试</h1>
    </div>

    <el-card>
      <el-form :model="examForm" label-width="120px">
        <el-form-item label="考试名称">
          <el-input v-model="examForm.title" placeholder="请输入考试名称" />
        </el-form-item>

        <el-form-item label="考试描述">
          <el-input
            v-model="examForm.description"
            type="textarea"
            :rows="4"
            placeholder="请输入考试描述"
          />
        </el-form-item>

        <el-form-item label="开始时间">
          <el-date-picker
            v-model="examForm.start_time"
            type="datetime"
            placeholder="选择开始时间"
          />
        </el-form-item>

        <el-form-item label="结束时间">
          <el-date-picker
            v-model="examForm.end_time"
            type="datetime"
            placeholder="选择结束时间"
          />
        </el-form-item>

        <el-form-item label="考试时长">
          <el-input-number v-model="examForm.duration" :min="1" :max="300" />
          <span style="margin-left: 8px">分钟</span>
        </el-form-item>

        <el-form-item label="总分">
          <el-input-number v-model="examForm.total_points" :min="1" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSubmit">创建考试</el-button>
          <el-button @click="router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.exam-create-page {
  max-width: 800px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 24px;
  color: #333;
  margin: 0;
}
</style>
