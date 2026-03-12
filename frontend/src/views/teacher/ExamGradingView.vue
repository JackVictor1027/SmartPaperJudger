<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { teacherApi } from '@/api/modules/teacher'
import type { StudentPaper, StudentPaperDetail, AnswerRecord, StudentPaperStatus } from '@/types'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)
const paperDetailLoading = ref(false)

// 答卷列表
const paperList = ref<StudentPaper[]>([])
const examInfo = ref<{ exam_id: string; exam_name: string; class_name: string } | null>(null)

// 当前选中的答卷详情
const currentPaper = ref<StudentPaperDetail | null>(null)

// 评分状态筛选
const statusFilter = ref<StudentPaperStatus | ''>('')
const statusOptions = [
  { label: '全部', value: '' },
  { label: '答卷中', value: 'answering' },
  { label: '等待阅卷', value: 'waiting' },
  { label: '已阅卷', value: 'judged' },
  { label: '成绩已发布', value: 'graded' }
]

// 暂存分数 - 使用对象存储，便于在模板中访问
const tempScores = ref<Record<number, number>>({})

// 获取某道题的分数
const getScore = (questionId: number) => {
  return tempScores.value[questionId] || 0
}

// 获取答卷列表
const fetchPaperList = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getGradingList(
      examId.value,
      statusFilter.value || undefined
    )
    examInfo.value = {
      exam_id: response.exam_id,
      exam_name: response.exam_name,
      class_name: response.class_name
    }
    paperList.value = response.papers
  } catch (error) {
    ElMessage.error('获取答卷列表失败')
  } finally {
    loading.value = false
  }
}

// 获取学生答卷详情
const fetchPaperDetail = async (studentId: number) => {
  paperDetailLoading.value = true
  try {
    const response = await teacherApi.getStudentPaper(examId.value, studentId)
    currentPaper.value = response
    // 初始化暂存分数
    tempScores.value = {}
    response.answers.forEach((answer: AnswerRecord) => {
      tempScores.value[answer.question_id] = answer.score
    })
  } catch (error) {
    ElMessage.error('获取答卷详情失败')
  } finally {
    paperDetailLoading.value = false
  }
}

// 选择答卷
const handleSelectPaper = (paper: StudentPaper) => {
  fetchPaperDetail(paper.student_id)
}

// 返回列表
const handleBackToList = () => {
  currentPaper.value = null
  tempScores.value = {}
}

// 更新分数
const handleScoreChange = (questionId: number, score: number) => {
  tempScores.value[questionId] = score
}

// 判断是否为客观题（自动评分）
const isObjectiveQuestion = (type: string) => {
  return type === 'single_choice' || type === 'multiple_choice'
}

// 获取状态标签类型
const getStatusType = (status: StudentPaperStatus) => {
  const typeMap: Record<StudentPaperStatus, string> = {
    answering: 'info',
    waiting: 'warning',
    judged: 'success',
    graded: 'success'
  }
  return typeMap[status] || 'info'
}

// 获取状态文本
const getStatusText = (status: StudentPaperStatus) => {
  const textMap: Record<StudentPaperStatus, string> = {
    answering: '答卷中',
    waiting: '等待阅卷',
    judged: '已阅卷',
    graded: '成绩已发布'
  }
  return textMap[status] || status
}

// 计算当前总分
const currentTotalScore = computed(() => {
  if (!currentPaper.value) return 0
  let total = 0
  Object.values(tempScores.value).forEach((score) => {
    total += score
  })
  return total
})

// 提交阅卷
const handleSubmitGrading = async () => {
  if (!currentPaper.value) return

  // 检查状态
  if (currentPaper.value.status !== 'waiting') {
    ElMessage.warning('只有等待阅卷状态的答卷允许评分')
    return
  }

  try {
    await ElMessageBox.confirm(
      '确认提交评分？提交后答卷状态将变为"已阅卷"。',
      '确认提交',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const scores = Object.entries(tempScores.value).map(([question_id, score]) => ({
      question_id: Number(question_id),
      score
    }))

    await teacherApi.submitGrading(examId.value, {
      student_id: currentPaper.value.student_id,
      scores
    })

    ElMessage.success('阅卷提交成功')
    // 返回列表并刷新
    handleBackToList()
    fetchPaperList()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('提交阅卷失败')
    }
  }
}

// 格式化答案显示
const formatAnswer = (answer: string) => {
  try {
    const parsed = JSON.parse(answer)
    if (parsed.options && parsed.correct_answer !== undefined) {
      // 选择题格式
      return `${parsed.options.join(' | ')}\n正确答案: ${parsed.correct_answer}`
    }
    return answer
  } catch {
    return answer
  }
}

// 格式化时间
const formatTime = (time: string) => {
  const date = new Date(time)
  return date.toLocaleString('zh-CN')
}

// 状态筛选变化
const handleStatusChange = () => {
  fetchPaperList()
}

onMounted(() => {
  fetchPaperList()
})
</script>

<template>
  <div class="exam-grading-page">
    <!-- 答卷列表视图 -->
    <div v-if="!currentPaper" class="list-view">
      <div class="page-header">
        <el-button @click="router.back()">返回</el-button>
        <h1>{{ examInfo?.exam_name || '阅卷' }} - 学生答卷列表</h1>
        <div style="width: 80px"></div>
      </div>

      <el-card class="filter-card">
        <div class="filter-row">
          <span class="filter-label">状态筛选：</span>
          <el-select v-model="statusFilter" placeholder="选择状态" @change="handleStatusChange" style="width: 150px">
            <el-option
              v-for="item in statusOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </div>
      </el-card>

      <el-card v-loading="loading" class="paper-list-card">
        <el-table :data="paperList" stripe class="paper-table">
          <el-table-column prop="sid" label="学号" width="120" />
          <el-table-column prop="student_name" label="学生姓名" width="120" />
          <el-table-column prop="class_name" label="班级" width="150" />
          <el-table-column label="答卷状态" width="120">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button
                type="primary"
                size="small"
                @click="handleSelectPaper(row)"
                :disabled="row.status === 'answering'"
              >
                {{ row.status === 'waiting' ? '阅卷' : '查看' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!loading && paperList.length === 0" description="暂无答卷" />
      </el-card>
    </div>

    <!-- 答卷详情视图 -->
    <div v-else class="detail-view">
      <div class="page-header">
        <el-button @click="handleBackToList">返回列表</el-button>
        <h1>学生答卷详情</h1>
        <el-button
          type="primary"
          :disabled="currentPaper.status !== 'waiting'"
          @click="handleSubmitGrading"
        >
          提交评分
        </el-button>
      </div>

      <div v-loading="paperDetailLoading" class="paper-detail">
        <!-- 学生信息 -->
        <el-card class="info-card">
          <div class="info-row">
            <span class="info-label">学号：</span>
            <span>{{ currentPaper.sid }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">姓名：</span>
            <span>{{ currentPaper.student_name }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">班级：</span>
            <span>{{ currentPaper.class_name }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">考试：</span>
            <span>{{ currentPaper.exam_name }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">科目：</span>
            <span>{{ currentPaper.subject }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">满分：</span>
            <span>{{ currentPaper.total_points }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">答卷状态：</span>
            <el-tag :type="getStatusType(currentPaper.status)">
              {{ getStatusText(currentPaper.status) }}
            </el-tag>
          </div>
        </el-card>

        <!-- 答题记录 -->
        <el-card class="answers-card">
          <template #header>
            <div class="card-header">
              <span>答题记录</span>
              <el-tag type="info">当前总分: {{ currentTotalScore }}</el-tag>
            </div>
          </template>

          <div v-for="(answer, index) in currentPaper.answers" :key="answer.record_id" class="answer-item">
            <div class="question-header">
              <span class="question-index">第 {{ index + 1 }} 题</span>
              <el-tag size="small" :type="isObjectiveQuestion(answer.question_type) ? 'success' : 'warning'">
                {{ isObjectiveQuestion(answer.question_type) ? '客观题' : '主观题' }}
              </el-tag>
              <span class="question-point">满分: {{ answer.max_point }}</span>
            </div>
            <div class="question-content">
              <div class="content-label">题目内容：</div>
              <div class="content-text">{{ answer.question_description }}</div>
            </div>
            <div class="answer-content">
              <div class="content-label">学生答案：</div>
              <div class="content-text student-answer">{{ answer.student_answer || '未作答' }}</div>
            </div>
            <div v-if="isObjectiveQuestion(answer.question_type)" class="correct-answer">
              <div class="content-label">正确答案：</div>
              <div class="content-text">{{ answer.correct_answer }}</div>
            </div>
            <div class="score-input">
              <div class="content-label">
                得分：
                <el-input-number
                  v-model="tempScores[answer.question_id]"
                  :min="0"
                  :max="answer.max_point"
                  :precision="1"
                  :step="0.5"
                  :disabled="currentPaper.status !== 'waiting'"
                  size="small"
                  @change="(val) => handleScoreChange(answer.question_id, val)"
                />
                <span class="score-tip">/ {{ answer.max_point }}</span>
              </div>
              <div v-if="!isObjectiveQuestion(answer.question_type)" class="score-tip-text">
                * 主观题需要教师手动评分
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped>
.exam-grading-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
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

.filter-card {
  margin-bottom: 20px;
}

.filter-row {
  display: flex;
  align-items: center;
}

.filter-label {
  margin-right: 12px;
  font-weight: 500;
}

.paper-list-card,
.info-card,
.answers-card {
  margin-bottom: 20px;
}

.paper-table {
  width: 100%;
}

.paper-detail {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.info-row {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}

.info-label {
  font-weight: 500;
  width: 80px;
  color: #606266;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.answer-item {
  padding: 20px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 20px;
  background: #fafafa;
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
  border-bottom: 1px solid #e4e7ed;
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
.correct-answer {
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
  background: #fff;
  padding: 12px;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
}

.correct-answer {
  color: #67c23a;
}

.score-input {
  display: flex;
  align-items: center;
  gap: 16px;
}

.score-tip {
  color: #909399;
  margin-left: 8px;
}

.score-tip-text {
  color: #909399;
  font-size: 12px;
}
</style>
