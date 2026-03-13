<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { studentApi } from '@/api/modules/student'
import type { Exam } from '@/types'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)
const exam = ref<Exam & { questions?: any[] } | null>(null)
const answers = ref<Record<number, string>>({})

// 获取考试详情
const fetchExamDetail = async () => {
  loading.value = true
  try {
    const response = await studentApi.getExamDetail(examId.value)
    exam.value = response
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '获取考试详情失败')
    router.back()
  } finally {
    loading.value = false
  }
}

// 格式化时间
const formatTime = (time: string | null) => {
  if (!time) return '-'
  const date = new Date(time)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${minutes}`
}

// 格式化时长
const formatDuration = (minutes: number) => {
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (hours > 0) {
    return `${hours}小时${mins}分钟`
  }
  return `${mins}分钟`
}

// 获取考试状态
const examStatus = computed(() => {
  if (!exam.value) return null

  // 已提交
  if (exam.value.submitted) {
    return {
      text: '已提交',
      color: '#67C23A',
      canAnswer: false
    }
  }

  const now = new Date()
  const start = exam.value.start_time ? new Date(exam.value.start_time) : null
  const end = exam.value.end_time ? new Date(exam.value.end_time) : null

  if (start && now < start) {
    return {
      text: '未开始',
      color: '#606266',
      canAnswer: false
    }
  }

  if (start && end && now >= start && now < end) {
    return {
      text: '进行中',
      color: '#1E90FF',
      canAnswer: true
    }
  }

  if (end && now >= end) {
    return {
      text: '已结束',
      color: '#909399',
      canAnswer: false
    }
  }

  return {
    text: '未开始',
    color: '#606266',
    canAnswer: false
  }
})

// 是否有题目（只有在考试进行中后端才会返回题目）
const hasQuestions = computed(() => {
  return exam.value?.questions && exam.value.questions.length > 0
})

// 获取题目类型文本
const getQuestionTypeText = (type: string) => {
  const typeMap: Record<string, string> = {
    single_choice: '单选题',
    multi_choice: '多选题',
    short_answer: '简答题',
    code: '编程题'
  }
  return typeMap[type] || type
}

// 处理选项点击（单选）
const handleSingleChoice = (questionId: number, optionIndex: string) => {
  answers.value[questionId] = optionIndex
}

// 处理选项点击（多选）
const handleMultipleChoice = (questionId: number, optionIndex: string) => {
  if (!answers.value[questionId]) {
    answers.value[questionId] = []
  }
  const current = answers.value[questionId] as any as string[]
  const index = current.indexOf(optionIndex)
  if (index > -1) {
    current.splice(index, 1)
  } else {
    current.push(optionIndex)
  }
  if (current.length === 0) {
    delete answers.value[questionId]
  }
}

// 检查单选题是否已选
const isSingleSelected = (questionId: number, optionIndex: string) => {
  return answers.value[questionId] === optionIndex
}

// 检查多选题是否已选
const isMultipleSelected = (questionId: number, optionIndex: string) => {
  const current = answers.value[questionId] as any as string[]
  return current?.includes(optionIndex) || false
}

// 提交答案
const handleSubmit = async () => {
  if (!exam.value) return

  // 检查是否所有题目都已作答
  if (hasQuestions.value) {
    const answeredCount = Object.keys(answers.value).length
    const totalQuestions = exam.value.questions!.length
    if (answeredCount < totalQuestions) {
      const confirmed = await ElMessage.warning({
        message: `还有 ${totalQuestions - answeredCount} 道题目未作答，确定要提交吗？`,
        duration: 0,
        showClose: true
      })
      // 这里需要使用 ElMessageBox 替代，暂时继续
    }
  }

  try {
    const answerArray = Object.entries(answers.value).map(([questionId, answer]) => ({
      question_id: Number(questionId),
      answer: Array.isArray(answer) ? answer.join(',') : answer
    }))

    await studentApi.submitExam(examId.value, { answers: answerArray })
    ElMessage.success('提交成功')
    router.push('/student/exams')
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '提交失败，请重试')
  }
}

onMounted(() => {
  fetchExamDetail()
})
</script>

<template>
  <div class="take-exam-page" v-loading="loading">
    <!-- 页面顶部 -->
    <div class="page-header">
      <el-button @click="router.back()" :icon="'ArrowLeft'">返回</el-button>
      <h1>参加考试</h1>
      <div v-if="examStatus?.canAnswer" class="header-actions">
        <el-button type="primary" @click="handleSubmit">提交答案</el-button>
      </div>
    </div>

    <!-- 考试基本信息卡片 -->
    <el-card v-if="exam" class="exam-info-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span class="card-title">考试信息</span>
          <el-tag v-if="examStatus" :type="examStatus.text === '进行中' ? 'primary' : examStatus.text === '已结束' ? 'info' : 'info'">
            {{ examStatus.text }}
          </el-tag>
        </div>
      </template>

      <div class="exam-info-content">
        <div class="info-row">
          <span class="info-label">考试名称：</span>
          <span class="info-value">{{ exam.exam_name }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">考试科目：</span>
          <span class="info-value">{{ exam.subject || '-' }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">学期：</span>
          <span class="info-value">{{ exam.semester || '-' }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">班级：</span>
          <span class="info-value">{{ exam.class_name || '-' }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">考试描述：</span>
          <span class="info-value">{{ exam.description || '-' }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">开始时间：</span>
          <span class="info-value">{{ formatTime(exam.start_time) }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">结束时间：</span>
          <span class="info-value">{{ formatTime(exam.end_time) }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">考试时限：</span>
          <span class="info-value">{{ formatDuration(exam.limit_time) }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">总分：</span>
          <span class="info-value">{{ exam.total_points }} 分</span>
        </div>
      </div>
    </el-card>

    <!-- 题目列表（仅在考试进行中且有题目时显示） -->
    <div v-if="examStatus?.canAnswer && hasQuestions" class="questions-container">
      <div v-for="(question, index) in exam.questions" :key="question.id" class="question-item">
        <el-card shadow="never">
          <div class="question-header">
            <el-tag size="small">{{ getQuestionTypeText(question.type) }}</el-tag>
            <span class="question-points">{{ question.points }} 分</span>
          </div>
          <div class="question-content">
            <p class="question-text">{{ index + 1 }}. {{ question.content }}</p>

            <!-- 单选题 -->
            <div v-if="question.type === 'single_choice'" class="options-list">
              <div
                v-for="(option, optIndex) in question.options"
                :key="optIndex"
                class="option-item"
                :class="{ selected: isSingleSelected(question.id, ['A', 'B', 'C', 'D'][optIndex]) }"
                @click="handleSingleChoice(question.id, ['A', 'B', 'C', 'D'][optIndex])"
              >
                <span class="option-label">{{ ['A', 'B', 'C', 'D'][optIndex] }}.</span>
                <span class="option-text">{{ option }}</span>
              </div>
            </div>

            <!-- 多选题 -->
            <div v-if="question.type === 'multi_choice'" class="options-list">
              <div
                v-for="(option, optIndex) in question.options"
                :key="optIndex"
                class="option-item"
                :class="{ selected: isMultipleSelected(question.id, ['A', 'B', 'C', 'D'][optIndex]) }"
                @click="handleMultipleChoice(question.id, ['A', 'B', 'C', 'D'][optIndex])"
              >
                <span class="option-label">{{ ['A', 'B', 'C', 'D'][optIndex] }}.</span>
                <span class="option-text">{{ option }}</span>
              </div>
            </div>

            <!-- 简答题 -->
            <div v-if="question.type === 'short_answer'" class="text-answer">
              <el-input
                v-model="answers[question.id]"
                type="textarea"
                :rows="4"
                placeholder="请输入你的答案..."
              />
            </div>

            <!-- 编程题 -->
            <div v-if="question.type === 'code'" class="text-answer">
              <div class="code-notice">
                <el-alert
                  type="info"
                  :closable="false"
                  show-icon
                >
                  <template #title>
                    <strong>代码格式要求：</strong>
                  </template>
                  <p>请定义一个名为 <code>solution</code> 的函数作为程序入口，例如：</p>
                  <pre><code>def solution():
    # 你的代码逻辑
    result = []
    # ...
    return result</code></pre>
                  <p>AI判卷系统会自动调用 <code>solution()</code> 函数进行测试。</p>
                </el-alert>
              </div>
              <el-input
                v-model="answers[question.id]"
                type="textarea"
                :rows="12"
                placeholder="请输入你的代码..."
              />
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 无权限访问提示 -->
    <el-card v-else-if="examStatus && !examStatus.canAnswer" class="no-permission-card" shadow="never">
      <el-empty :description="`考试${examStatus.text}，无法查看题目`">
        <el-button type="primary" @click="router.back()">返回</el-button>
      </el-empty>
    </el-card>

    <!-- 无题目提示 -->
    <el-card v-else-if="!hasQuestions" class="no-permission-card" shadow="never">
      <el-empty description="当前无法查看题目" />
    </el-card>
  </div>
</template>

<style scoped>
.take-exam-page {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;
  min-height: calc(100vh - 40px);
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
  flex: 1;
  text-align: center;
}

.header-actions {
  display: flex;
  gap: 12px;
}

/* 考试信息卡片 */
.exam-info-card {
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

.exam-info-content {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px 24px;
}

.info-row {
  display: flex;
  align-items: baseline;
}

.info-label {
  color: #606266;
  font-size: 14px;
  margin-right: 8px;
  white-space: nowrap;
}

.info-value {
  color: #303133;
  font-size: 14px;
  font-weight: 500;
}

/* 题目容器 */
.questions-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.question-item {
  width: 100%;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.question-points {
  color: #409eff;
  font-weight: 600;
}

.question-content {
  padding: 8px 0;
}

.question-text {
  font-size: 16px;
  color: #303133;
  line-height: 1.8;
  margin: 0 0 16px 0;
}

/* 选项列表 */
.options-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.option-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.option-item:hover {
  border-color: #409eff;
  background: #f5f8ff;
}

.option-item.selected {
  border-color: #409eff;
  background: #e6f4ff;
}

.option-label {
  font-weight: 600;
  color: #606266;
  margin-right: 12px;
  min-width: 24px;
}

.option-text {
  flex: 1;
  color: #303133;
}

/* 文本答案 */
.text-answer {
  margin-top: 16px;
}

/* 无权限卡片 */
.no-permission-card {
  text-align: center;
}

/* 响应式 */
@media (max-width: 768px) {
  .take-exam-page {
    padding: 16px;
  }

  .exam-info-content {
    grid-template-columns: 1fr;
  }

  .page-header {
    flex-wrap: wrap;
    gap: 12px;
  }

  .page-header h1 {
    order: -1;
    width: 100%;
  }
}
</style>