<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Loading } from '@element-plus/icons-vue'
import { studentApi } from '@/api/modules/student'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)
const paperDetail = ref<any>(null)
const errorMessage = ref('')

// 获取试卷详情
const fetchPaperDetail = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    console.log('Fetching paper detail for examId:', examId.value)
    const response = await studentApi.getExamResult(examId.value)
    console.log('Received response:', response)
    console.log('Response type:', typeof response)
    console.log('Response keys:', response ? Object.keys(response) : 'null')
    console.log('exam_name:', response?.exam_name)
    console.log('answers:', response?.answers)
    paperDetail.value = response
  } catch (error: any) {
    console.error('Error fetching paper detail:', error)
    const errorMsg = error.response?.data?.detail || error.message || '获取试卷详情失败'
    errorMessage.value = errorMsg
    ElMessage.error(errorMsg)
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

// 判断是否为客观题（自动评分）
const isObjectiveQuestion = (type: string) => {
  return type === 'single_choice' || type === 'multi_choice'
}

// 获取题型名称
const getQuestionTypeName = (type: string) => {
  const typeMap: Record<string, string> = {
    single_choice: '单选题',
    multi_choice: '多选题',
    short_answer: '简答题',
    code: '编程题'
  }
  return typeMap[type] || type
}

// 获取状态文本
const getStatusText = (status: string) => {
  const textMap: Record<string, string> = {
    graded: '成绩已发布',
    judged: '已阅卷'
  }
  return textMap[status] || status
}

// 格式化选择题答案
const formatChoiceAnswer = (answer: string, questionType: string, options: string[]) => {
  if (!answer) return '未作答'
  if (questionType === 'single_choice') {
    const index = options.indexOf(answer)
    if (index !== -1) {
      const letter = String.fromCharCode(65 + index)
      return `${letter}. ${answer}`
    }
    return answer
  } else if (questionType === 'multiple_choice') {
    const selectedOptions = answer.split(',').filter(Boolean)
    const formatted = selectedOptions.map(opt => {
      const index = options.indexOf(opt)
      if (index !== -1) {
        const letter = String.fromCharCode(65 + index)
        return `${letter}. ${opt}`
      }
      return opt
    })
    return formatted.join(', ')
  }
  return answer
}

// 格式化正确答案显示
const formatCorrectAnswer = (answer: string, questionType: string, options: string[]) => {
  if (!answer) return '-'
  if (questionType === 'single_choice' || questionType === 'multiple_choice') {
    return formatChoiceAnswer(answer, questionType, options)
  }
  return answer
}

// 计算得分百分比
const getScorePercentage = (score: number, maxPoint: number) => {
  if (maxPoint === 0) return 0
  return Math.round((score / maxPoint) * 100)
}

// 获取分数颜色
const getScoreColor = (score: number, maxPoint: number) => {
  const percentage = getScorePercentage(score, maxPoint)
  if (percentage >= 90) return '#28A745'
  if (percentage >= 60) return '#FFC107'
  return '#DC3545'
}

onMounted(() => {
  fetchPaperDetail()
})
</script>

<template>
  <div class="exam-result-detail-view">
    <div class="page-header">
      <el-button @click="router.back()" :icon="ArrowLeft">返回</el-button>
      <h2 class="page-title">试卷详情</h2>
      <div style="width: 80px"></div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading" :size="32">
        <Loading />
      </el-icon>
      <p>加载中...</p>
      <p class="debug-info">examId: {{ examId }}</p>
    </div>

    <!-- 数据内容 -->
    <div v-else-if="paperDetail" class="detail-container">
      <!-- 考试信息卡片 -->
      <el-card class="info-card" shadow="never">
        <template #header>
          <div class="card-header">
            <span class="card-title">考试信息</span>
          </div>
        </template>

        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">考试名称：</span>
            <span class="info-value">{{ paperDetail.exam_name }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">考试科目：</span>
            <span class="info-value">{{ paperDetail.subject || '-' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">学期：</span>
            <span class="info-value">{{ paperDetail.semester || '-' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">班级：</span>
            <span class="info-value">{{ paperDetail.class_name }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">学号：</span>
            <span class="info-value">{{ paperDetail.sid }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">姓名：</span>
            <span class="info-value">{{ paperDetail.student_name }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">考试时间：</span>
            <span class="info-value">{{ formatTime(paperDetail.start_time) }} ~ {{ formatTime(paperDetail.end_time) }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">答卷状态：</span>
            <el-tag type="success">{{ getStatusText(paperDetail.paper_status) }}</el-tag>
          </div>
        </div>
      </el-card>

      <!-- 成绩卡片 -->
      <el-card class="score-card" shadow="never">
        <div class="score-display">
          <div class="score-label">总分</div>
          <div class="score-value" :style="{ color: getScoreColor(paperDetail.score, paperDetail.total_points) }">
            {{ paperDetail.score }}
          </div>
          <div class="score-total">/ {{ paperDetail.total_points }} 分</div>
          <div class="score-percentage">
            得分率：{{ getScorePercentage(paperDetail.score, paperDetail.total_points) }}%
          </div>
        </div>
      </el-card>

      <!-- 答题记录卡片 -->
      <el-card class="answers-card" shadow="never">
        <template #header>
          <div class="card-header">
            <span class="card-title">答题详情</span>
          </div>
        </template>

        <div v-for="(answer, index) in paperDetail.answers" :key="answer.record_id" class="answer-item">
          <!-- 题目头部 -->
          <div class="question-header">
            <span class="question-index">第 {{ index + 1 }} 题</span>
            <el-tag size="small" :type="isObjectiveQuestion(answer.question_type) ? 'success' : 'warning'">
              {{ getQuestionTypeName(answer.question_type) }}
            </el-tag>
            <span class="question-point">满分: {{ answer.max_point }}</span>
          </div>

          <!-- 题目内容 -->
          <div class="question-content">
            <div class="content-label">题目内容：</div>
            <div class="content-text">{{ answer.question_description }}</div>
          </div>

          <!-- 学生答案 -->
          <div class="answer-content">
            <div class="content-label">你的答案：</div>
            <div class="content-text student-answer">
              <template v-if="isObjectiveQuestion(answer.question_type)">
                {{ formatChoiceAnswer(answer.student_answer, answer.question_type, answer.options) }}
              </template>
              <template v-else>
                {{ answer.student_answer || '未作答' }}
              </template>
            </div>
          </div>

          <!-- 正确答案 -->
          <div class="correct-answer">
            <div class="content-label">正确答案：</div>
            <div class="content-text">
              <template v-if="isObjectiveQuestion(answer.question_type)">
                {{ formatCorrectAnswer(answer.correct_answer, answer.question_type, answer.options) }}
              </template>
              <template v-else>
                {{ answer.correct_answer }}
              </template>
            </div>
          </div>

          <!-- 得分 -->
          <div class="score-display-item">
            <div class="content-label">得分：</div>
            <div class="score-info">
              <span class="score-number" :style="{ color: getScoreColor(answer.score, answer.max_point) }">
                {{ answer.score }}
              </span>
              <span class="score-divider">/</span>
              <span class="score-max">{{ answer.max_point }}</span>
              <span class="score-percentage-item">（{{ getScorePercentage(answer.score, answer.max_point) }}%）</span>
            </div>
          </div>

          <!-- 题目解析（如果有） -->
          <div v-if="answer.analysis" class="analysis-content">
            <div class="content-label">题目解析：</div>
            <div class="content-text analysis-text">{{ answer.analysis }}</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 空状态 -->
    <div v-else-if="errorMessage" class="error-state">
      <el-result icon="error" title="加载失败" :sub-title="errorMessage">
        <template #extra>
          <el-button type="primary" @click="fetchPaperDetail">重新加载</el-button>
          <el-button @click="router.back()">返回</el-button>
        </template>
      </el-result>
    </div>

    <!-- 空状态 -->
    <div v-else class="empty-state">
      <el-empty description="暂无数据" />
    </div>
  </div>
</template>

<style scoped>
.exam-result-detail-view {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-shrink: 0;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #333333;
  margin: 0;
}

.detail-container {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-right: 8px;
}

.info-card,
.score-card,
.answers-card {
  border-radius: 4px;
  flex-shrink: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #333333;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.info-item {
  display: flex;
  align-items: center;
}

.info-label {
  font-weight: 500;
  color: #606266;
  min-width: 80px;
}

.info-value {
  color: #303133;
}

.score-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.score-display {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 8px 0;
}

.score-label {
  font-size: 18px;
  opacity: 0.9;
}

.score-value {
  font-size: 36px;
  font-weight: bold;
}

.score-total {
  font-size: 18px;
  opacity: 0.9;
}

.score-percentage {
  font-size: 14px;
  opacity: 0.85;
}

.answer-item {
  padding: 20px;
  border: 1px solid #EBEEF5;
  border-radius: 8px;
  margin-bottom: 20px;
  background: #FAFAFA;
}

.answer-item:last-child {
  margin-bottom: 0;
}

.question-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #E4E7ED;
}

.question-index {
  font-weight: 600;
  font-size: 16px;
  color: #303133;
}

.question-point {
  color: #909399;
  font-size: 14px;
}

.question-content,
.answer-content,
.correct-answer,
.score-display-item,
.analysis-content {
  margin-bottom: 16px;
}

.content-label {
  font-weight: 500;
  color: #606266;
  margin-bottom: 8px;
}

.content-text {
  color: #303133;
  line-height: 1.6;
  white-space: pre-wrap;
}

.student-answer {
  background: #FFFFFF;
  padding: 12px;
  border-radius: 4px;
  border: 1px solid #DCDFE6;
  min-height: 40px;
}

.correct-answer {
  color: #67C23A;
}

.analysis-text {
  color: #909399;
  background: #F5F7FA;
  padding: 12px;
  border-radius: 4px;
  font-style: italic;
}

.score-display-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.score-info {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.score-number {
  font-size: 20px;
  font-weight: 600;
}

.score-divider {
  color: #909399;
  margin: 0 4px;
}

.score-max {
  color: #606266;
  font-size: 16px;
}

.score-percentage-item {
  color: #909399;
  font-size: 14px;
}

.empty-state,
.loading-state,
.error-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

.debug-info {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}

/* 自定义滚动条 */
.detail-container::-webkit-scrollbar {
  width: 6px;
}

.detail-container::-webkit-scrollbar-thumb {
  background: #DCDFE6;
  border-radius: 3px;
}

.detail-container::-webkit-scrollbar-track {
  background: transparent;
}
</style>