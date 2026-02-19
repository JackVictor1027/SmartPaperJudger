<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {teacherApi} from "@/api";

const router = useRouter()

const examForm = ref({
  exam_name: '',
  description: '',
  semester: '',
  subject: '',
  class_name: '',
  start_time: '',
  end_time: '',
  limit_time: 60,
  total_points: 100,
  creator_id: 1 // TODO: 从登录状态获取教师ID
})

const loading = ref(false)

const handleSubmit = async () => {
  // 表单验证
  if (!examForm.value.exam_name) {
    ElMessage.warning('请输入考试名称')
    return
  }
  if (!examForm.value.semester) {
    ElMessage.warning('请选择学期')
    return
  }
  if (!examForm.value.subject) {
    ElMessage.warning('请输入科目')
    return
  }
  if (!examForm.value.class_name) {
    ElMessage.warning('请输入班级名称')
    return
  }
  if (!examForm.value.start_time) {
    ElMessage.warning('请选择开始时间')
    return
  }

  loading.value = true
  try {
    // 格式化时间（使用北京时间）
    const formatDateTime = (dateStr: string) => {
      if (!dateStr) return null
      const date = new Date(dateStr)
      // 格式化为 YYYY-MM-DD HH:MM:SS
      const year = date.getFullYear()
      const month = String(date.getMonth() + 1).padStart(2, '0')
      const day = String(date.getDate()).padStart(2, '0')
      const hours = String(date.getHours()).padStart(2, '0')
      const minutes = String(date.getMinutes()).padStart(2, '0')
      const seconds = String(date.getSeconds()).padStart(2, '0')
      return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
    }

    const requestData = {
      exam_name: examForm.value.exam_name,
      description: examForm.value.description,
      semester: examForm.value.semester,
      subject: examForm.value.subject,
      class_name: examForm.value.class_name,
      start_time: formatDateTime(examForm.value.start_time),
      end_time: formatDateTime(examForm.value.end_time),
      limit_time: examForm.value.limit_time,
      total_points: examForm.value.total_points,
      creator_id: examForm.value.creator_id
    }

    const response = await teacherApi.createExam(requestData)

    ElMessage.success('考试创建成功')
    router.push('/teacher/exams')
  } catch (error: any) {
    console.error('创建考试失败:', error)
    ElMessage.error(error.response?.data?.detail || '创建考试失败')
  } finally {
    loading.value = false
  }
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
          <el-input v-model="examForm.exam_name" placeholder="请输入考试名称" />
        </el-form-item>

        <el-form-item label="学期">
          <el-select v-model="examForm.semester" placeholder="请选择学期" style="width: 100%">
            <el-option label="2026第一学年" value="2026第一学年" />
            <el-option label="2024第一学年" value="2024第一学年" />
            <el-option label="2025第一学年" value="2025第一学年" />
            <el-option label="2025第二学年" value="2025第二学年" />
          </el-select>
        </el-form-item>

        <el-form-item label="科目">
          <el-input v-model="examForm.subject" placeholder="请输入科目，如：数学、语文、英语" />
        </el-form-item>

        <el-form-item label="班级名称">
          <el-input v-model="examForm.class_name" placeholder="请输入班级名称，如：一班、二班" />
        </el-form-item>

        <el-form-item label="考试描述">
          <el-input
            v-model="examForm.description"
            type="textarea"
            :rows="4"
            placeholder="请输入考试描述（可选）"
          />
        </el-form-item>

        <el-form-item label="开始时间">
          <el-date-picker
            v-model="examForm.start_time"
            type="datetime"
            placeholder="选择开始时间"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="结束时间">
          <el-date-picker
            v-model="examForm.end_time"
            type="datetime"
            placeholder="选择结束时间（可选）"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="考试时长">
          <el-input-number v-model="examForm.limit_time" :min="1" :max="300" />
          <span style="margin-left: 8px">分钟</span>
        </el-form-item>

        <el-form-item label="总分">
          <el-input-number v-model="examForm.total_points" :min="1" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="loading">创建考试</el-button>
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
