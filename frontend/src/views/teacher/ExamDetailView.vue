<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Delete, Edit, CirclePlus, Back } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import type { ExamDetail, Question, QuestionBank, QuestionForm, ExamStatus } from '@/types'

const route = useRoute()
const router = useRouter()

const examId = ref(Number(route.params.id))
const loading = ref(false)
const saving = ref(false)

// 考试详情
const examDetail = ref<ExamDetail | null>(null)

// 题库列表
const questionBanks = ref<QuestionBank[]>([])

// 选中的题库
const selectedBankId = ref<number | null>(null)

// 题库中的题目列表（用于选择）
const bankQuestions = ref<QuestionForm[]>([])

// 已选择的题目ID（在添加对话框中）
const selectedQuestionIds = ref<number[]>([])

// 题目分值映射（在添加对话框中）
const questionPoints = ref<Record<number, number>>({})

// 选中要删除的题目ID
const selectedQuestionIdsForDelete = ref<Set<number>>(new Set())

// 对话框状态
const addQuestionDialogVisible = ref(false)
const bankQuestionsLoading = ref(false)
const editExamDialogVisible = ref(false)

// 编辑考试表单数据
const editExamForm = ref({
  exam_name: '',
  description: '',
  semester: '',
  subject: '',
  class_name: '',
  start_time: '',
  end_time: '',
  limit_time: 0,
  total_points: 100
})

// 获取考试详情
const fetchExamDetail = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getExamDetail(examId.value)
    examDetail.value = response
  } catch (error) {
    ElMessage.error('获取考试详情失败')
  } finally {
    loading.value = false
  }
}

// 获取题库列表
const fetchQuestionBanks = async () => {
  try {
    const response = await teacherApi.getQuestionBanks({ page: 1, page_size: 1000 })
    questionBanks.value = response.items
  } catch (error) {
    ElMessage.error('获取题库列表失败')
  }
}

// 题库选择改变
const handleBankChange = async (bankId: number) => {
  if (!bankId) {
    bankQuestions.value = []
    selectedQuestionIds.value = []
    questionPoints.value = {}
    return
  }
  bankQuestionsLoading.value = true
  try {
    const response = await teacherApi.getQuestions(bankId)
    bankQuestions.value = response

    // 初始化题目分值（已添加的题目使用其原有分值，新题目默认10分）
    const newPoints: Record<number, number> = {}
    response.forEach(q => {
      const qId = q.id!
      const existingQuestion = examDetail.value?.questions.find(eq => eq.id === qId)
      newPoints[qId] = existingQuestion?.points ?? 10
    })
    questionPoints.value = newPoints

    // 自动选中已在考试中的题目
    if (examDetail.value) {
      const examQuestionIds = examDetail.value.questions.map(q => q.id)
      selectedQuestionIds.value = response
        .filter(q => examQuestionIds.includes(q.id!))
        .map(q => q.id!)
        .filter(id => id !== undefined)
    } else {
      selectedQuestionIds.value = []
    }
  } catch (error) {
    ElMessage.error('获取题目列表失败')
  } finally {
    bankQuestionsLoading.value = false
  }
}

// 获取考试中已有的题目ID集合
const existingQuestionIds = computed(() => {
  if (!examDetail.value) return new Set<number>()
  return new Set(examDetail.value.questions.map(q => q.id))
})

// 判断题目是否已添加到考试中
const isQuestionInExam = (questionId: number) => {
  return existingQuestionIds.value.has(questionId)
}

// 获取可选择的题目数量（未添加的题目）
const selectableQuestionCount = computed(() => {
  return bankQuestions.value.filter(q => !isQuestionInExam(q.id!)).length
})

// 打开添加题目对话框
const openAddQuestionDialog = () => {
  if (examDetail.value && examDetail.value.status !== 'draft') {
    ElMessage.warning('只有草稿状态的考试可以添加题目')
    return
  }
  selectedBankId.value = null
  bankQuestions.value = []
  selectedQuestionIds.value = []
  questionPoints.value = {}
  addQuestionDialogVisible.value = true
}

// 添加题目到考试
const handleAddQuestions = async () => {
  // 过滤出真正需要添加的题目（不在考试中的题目）
  const newQuestionIds = selectedQuestionIds.value.filter(id => !isQuestionInExam(id))

  if (newQuestionIds.length === 0) {
    ElMessage.warning('没有需要添加的新题目')
    return
  }

  saving.value = true
  try {
    // 构建题目分值映射（只包含新添加的题目）
    const pointsMap: Record<number, number> = {}
    for (const questionId of newQuestionIds) {
      pointsMap[questionId] = questionPoints.value[questionId] || 10
    }

    await teacherApi.addQuestionsToExam(examId.value, newQuestionIds, pointsMap)
    ElMessage.success(`成功添加 ${newQuestionIds.length} 道题目`)
    addQuestionDialogVisible.value = false
    fetchExamDetail()
  } catch (error) {
    ElMessage.error('添加题目失败')
  } finally {
    saving.value = false
  }
}

// 从考试中删除题目
const handleRemoveQuestion = async (question: Question) => {
  if (examDetail.value && examDetail.value.status !== 'draft') {
    ElMessage.warning('只有草稿状态的考试可以删除题目')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除题目"${question.content}"吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await teacherApi.removeQuestionFromExam(examId.value, question.id)
    ElMessage.success('删除成功')
    fetchExamDetail()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 题目选择改变（保留兼容性）
const handleQuestionSelectionChange = (selection: any[]) => {
  // 只允许选择未添加的题目
  const selectableIds = selection.filter(id => !isQuestionInExam(Number(id)))
  // 保留已添加的题目ID
  const existingIds = Array.from(existingQuestionIds.value).filter(id =>
    bankQuestions.value.some(q => q.id === id)
  )
  selectedQuestionIds.value = [...existingIds, ...selectableIds.map(Number)]
}

// 处理单个题目复选框变化
const handleQuestionCheckboxChange = (questionId: number, checked: boolean | string | number) => {
  // 已添加到考试的题目不允许修改状态
  if (isQuestionInExam(questionId)) {
    return
  }

  const isChecked = Boolean(checked)
  if (isChecked) {
    if (!selectedQuestionIds.value.includes(questionId)) {
      selectedQuestionIds.value.push(questionId)
    }
  } else {
    const index = selectedQuestionIds.value.indexOf(questionId)
    if (index > -1) {
      selectedQuestionIds.value.splice(index, 1)
    }
  }
}

// 全选当前页题目（只选未添加的）
const handleSelectAll = () => {
  // 保留已添加的题目
  const existingIds = Array.from(existingQuestionIds.value).filter(id =>
    bankQuestions.value.some(q => q.id === id)
  )
  // 添加所有未添加的题目
  const newIds = bankQuestions.value
    .filter(q => !isQuestionInExam(q.id!))
    .map(q => q.id!)
    .filter(id => id !== undefined)
  selectedQuestionIds.value = [...existingIds, ...newIds]
}

// 格式化时间
const formatTime = (time: string) => {
  return new Date(time).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  })
}

// 格式化时长
const formatDuration = (minutes: number) => {
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (hours > 0) {
    return `${hours}小时${mins > 0 ? mins + '分钟' : ''}`
  }
  return `${mins}分钟`
}

// 状态标签类型
const getStatusType = (status: ExamStatus) => {
  const statusMap: Record<ExamStatus, any> = {
    draft: 'info',
    published: 'success',
    in_progress: 'primary',
    finished: 'warning',
    graded: 'success'
  }
  return statusMap[status] || 'info'
}

// 状态文本
const getStatusText = (status: ExamStatus) => {
  const statusMap: Record<ExamStatus, string> = {
    draft: '草稿',
    published: '已发布',
    ongoing: '进行中',
    finished: '已结束',
  }
  return statusMap[status] || status
}

// 是否可以编辑（只有草稿状态可以编辑）
const canEdit = computed(() => {
  return examDetail.value && examDetail.value.status === 'draft'
})

// 已添加的题目数量
const questionCount = computed(() => {
  return examDetail.value?.questions.length || 0
})

// 打开编辑考试对话框
const openEditExamDialog = () => {
  if (!examDetail.value) return

  // 格式化时间用于表单显示
  const formatDateForInput = (dateStr: string) => {
    const date = new Date(dateStr)
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    const seconds = String(date.getSeconds()).padStart(2, '0')
    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
  }

  editExamForm.value = {
    exam_name: examDetail.value.exam_name,
    description: examDetail.value.description || '',
    semester: examDetail.value.semester,
    subject: examDetail.value.subject,
    class_name: examDetail.value.class_name,
    start_time: examDetail.value.start_time ? formatDateForInput(examDetail.value.start_time) : '',
    end_time: examDetail.value.end_time ? formatDateForInput(examDetail.value.end_time) : '',
    limit_time: examDetail.value.limit_time,
    total_points: examDetail.value.total_points
  }
  editExamDialogVisible.value = true
}

// 保存考试基本信息
const handleSaveExam = async () => {
  if (!examDetail.value) return

  // 验证表单
  if (!editExamForm.value.exam_name) {
    ElMessage.warning('请输入考试名称')
    return
  }
  if (!editExamForm.value.semester) {
    ElMessage.warning('请选择学期')
    return
  }
  if (!editExamForm.value.subject) {
    ElMessage.warning('请输入考试科目')
    return
  }
  if (!editExamForm.value.class_name) {
    ElMessage.warning('请输入班级名称')
    return
  }
  if (!editExamForm.value.start_time) {
    ElMessage.warning('请选择开始时间')
    return
  }
  if (!editExamForm.value.limit_time || editExamForm.value.limit_time <= 0) {
    ElMessage.warning('请输入有效的考试时限')
    return
  }
  if (!editExamForm.value.total_points || editExamForm.value.total_points <= 0) {
    ElMessage.warning('请输入有效的总分')
    return
  }

  saving.value = true
  try {
    await teacherApi.updateExam(examId.value, editExamForm.value)
    ElMessage.success('保存成功')
    editExamDialogVisible.value = false
    fetchExamDetail()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 是否有选中的题目用于批量删除
const hasSelectedQuestionsForDelete = computed(() => {
  return selectedQuestionIdsForDelete.value.size > 0
})

// 切换题目的选中状态（用于批量删除）
const toggleQuestionSelection = (questionId: number) => {
  if (selectedQuestionIdsForDelete.value.has(questionId)) {
    selectedQuestionIdsForDelete.value.delete(questionId)
  } else {
    selectedQuestionIdsForDelete.value.add(questionId)
  }
  // 触发响应式更新
  selectedQuestionIdsForDelete.value = new Set(selectedQuestionIdsForDelete.value)
}

// 判断题目是否被选中（用于批量删除）
const isQuestionSelectedForDelete = (questionId: number) => {
  return selectedQuestionIdsForDelete.value.has(questionId)
}

// 文本截断处理
const truncateText = (text: string, maxLength: number) => {
  if (!text) return ''
  if (text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

// 全选/取消全选题目（用于批量删除）
const toggleSelectAllQuestions = () => {
  if (examDetail.value) {
    if (selectedQuestionIdsForDelete.value.size === examDetail.value.questions.length) {
      // 如果已全选，则取消全选
      selectedQuestionIdsForDelete.value.clear()
    } else {
      // 否则全选
      selectedQuestionIdsForDelete.value = new Set(examDetail.value.questions.map(q => q.id))
    }
    // 触发响应式更新
    selectedQuestionIdsForDelete.value = new Set(selectedQuestionIdsForDelete.value)
  }
}

// 批量删除题目
const handleBatchDeleteQuestions = async () => {
  if (examDetail.value && examDetail.value.status !== 'draft') {
    ElMessage.warning('只有草稿状态的考试可以删除题目')
    return
  }

  if (selectedQuestionIdsForDelete.value.size === 0) {
    ElMessage.warning('请先选择要删除的题目')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedQuestionIdsForDelete.value.size} 道题目吗？`,
      '批量删除提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    saving.value = true
    const questionIds = Array.from(selectedQuestionIdsForDelete.value)

    // 批量删除题目
    await Promise.all(questionIds.map(id => teacherApi.removeQuestionFromExam(examId.value, id)))

    ElMessage.success(`成功删除 ${questionIds.length} 道题目`)
    selectedQuestionIdsForDelete.value.clear()
    fetchExamDetail()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  } finally {
    saving.value = false
  }
}

// 处理返回按钮点击（自动赋分逻辑）
const handleBack = async () => {
  if (!examDetail.value) {
    router.back()
    return
  }

  const questions = examDetail.value.questions
  if (questions.length === 0) {
    router.back()
    return
  }

  // 计算所有题目的总分
  const totalPoints = questions.reduce((sum, q) => sum + (q.points || 0), 0)
  const examTotalPoints = examDetail.value.total_points

  // 如果总分等于考试满分，直接返回
  if (totalPoints === examTotalPoints) {
    router.back()
    return
  }

  // 需要自动赋分
  const averagePoint = Math.floor(examTotalPoints / questions.length)
  const remainder = examTotalPoints % questions.length

  try {
    await ElMessageBox.confirm(
      `当前题目总分（${totalPoints}分）与考试满分（${examTotalPoints}分）不符，是否自动赋分？\n\n` +
      `自动赋分规则：\n` +
      `- 每道题平均 ${averagePoint} 分\n` +
      `- 前 ${remainder} 道题额外加 1 分\n` +
      `- 总分将达到 ${examTotalPoints} 分`,
      '自动赋分提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // 构建新的题目分值映射
    const newPointsMap: Record<number, number> = {}
    questions.forEach((q, index) => {
      // 前remainder道题额外加1分
      newPointsMap[q.id] = averagePoint + (index < remainder ? 1 : 0)
    })

    saving.value = true
    await teacherApi.updateQuestionPoints(examId.value, newPointsMap)
    ElMessage.success('自动赋分成功')
    router.back()
  } catch (error) {
    if (error === 'cancel') {
      // 用户取消，直接返回
      router.back()
    } else {
      ElMessage.error('自动赋分失败')
    }
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchExamDetail()
  fetchQuestionBanks()
})
</script>

<template>
  <div class="exam-detail-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <el-button :icon="Back" @click="handleBack" :loading="saving">返回</el-button>
      <h1 class="page-title">考试详情</h1>
      <div class="header-actions">
        <el-button
          v-if="canEdit"
          type="primary"
          :icon="CirclePlus"
          @click="openAddQuestionDialog"
        >
          添加题目
        </el-button>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-loading="loading">
      <!-- 考试基本信息 -->
      <el-card v-if="examDetail" class="info-card" shadow="never">
        <template #header>
          <div class="card-header">
            <span class="card-title">基本信息</span>
            <div class="card-header-right">
              <el-tag :type="getStatusType(examDetail.status)">
                {{ getStatusText(examDetail.status) }}
              </el-tag>
              <el-button
                type="primary"
                :icon="Edit"
                size="small"
                @click="openEditExamDialog"
              >
                编辑
              </el-button>
            </div>
          </div>
        </template>

        <el-descriptions :column="2" border>
          <el-descriptions-item label="考试名称">
            {{ examDetail.exam_name }}
          </el-descriptions-item>
          <el-descriptions-item label="考试科目">
            {{ examDetail.subject }}
          </el-descriptions-item>
          <el-descriptions-item label="所属班级">
            {{ examDetail.class_name }}
          </el-descriptions-item>
          <el-descriptions-item label="学期">
            {{ examDetail.semester }}
          </el-descriptions-item>
          <el-descriptions-item label="开始时间">
            {{ formatTime(examDetail.start_time) }}
          </el-descriptions-item>
          <el-descriptions-item label="结束时间">
            {{ formatTime(examDetail.end_time) }}
          </el-descriptions-item>
          <el-descriptions-item label="考试时限">
            {{ formatDuration(examDetail.limit_time) }}
          </el-descriptions-item>
          <el-descriptions-item label="总分">
            {{ examDetail.total_points }} 分
          </el-descriptions-item>
          <el-descriptions-item label="题目数量" :span="2">
            <el-tag type="info">{{ questionCount }} 题</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="考试描述" :span="2">
            {{ examDetail.description || '无' }}
          </el-descriptions-item>
        </el-descriptions>
      </el-card>

      <!-- 题目列表 -->
      <el-card v-if="examDetail" class="questions-card" shadow="never">
        <template #header>
          <div class="card-header">
            <div class="card-header-left">
              <span class="card-title">题目列表</span>
              <el-tag type="info">共 {{ questionCount }} 题</el-tag>
              <el-button
                v-if="canEdit && questionCount > 0"
                size="small"
                link
                @click="toggleSelectAllQuestions"
              >
                {{ selectedQuestionIdsForDelete.size === questionCount ? '取消全选' : '全选' }}
              </el-button>
            </div>
            <el-button
              v-if="canEdit && hasSelectedQuestionsForDelete"
              type="danger"
              size="small"
              :icon="Delete"
              :loading="saving"
              @click="handleBatchDeleteQuestions"
            >
              批量删除 ({{ selectedQuestionIdsForDelete.size }})
            </el-button>
          </div>
        </template>

        <div v-if="examDetail.questions.length === 0" class="empty-questions">
          <el-empty description="暂无题目，点击添加" />
        </div>

        <div v-else class="questions-list">
          <div
            v-for="(question, index) in examDetail.questions"
            :key="question.id"
            :class="['question-item', { 'question-item-selected': isQuestionSelectedForDelete(question.id) }]"
          >
            <div class="question-header">
              <div class="question-header-left">
                <el-checkbox
                  v-if="canEdit"
                  :model-value="isQuestionSelectedForDelete(question.id)"
                  @change="toggleQuestionSelection(question.id)"
                  class="question-checkbox"
                />
                <span class="question-number">第 {{ index + 1 }} 题</span>
              </div>
              <div class="question-actions">
                <el-tag size="small" type="success">{{ question.points }} 分</el-tag>
                <el-button
                  v-if="canEdit"
                  :icon="Delete"
                  size="small"
                  link
                  type="danger"
                  @click="handleRemoveQuestion(question)"
                >
                  删除
                </el-button>
              </div>
            </div>
            <div class="question-content">{{ question.content }}</div>
            <div v-if="question.options && question.options.length > 0" class="question-options">
              <div
                v-for="(option, optIndex) in question.options"
                :key="optIndex"
                class="option-item"
                :class="{
                  'correct-option': (question.type === 'single_choice' || question.type === 'multi_choice')
                                    && question.answer?.split(/[,，]/).map(a => a.trim()).includes(String.fromCharCode(65 + optIndex))
                }"
              >
                <span class="option-label">{{ String.fromCharCode(65 + optIndex) }}.</span>
                <span class="option-text">{{ option }}</span>
              </div>
            </div>
            <!-- 显示答案 -->
            <div v-if="question.answer" class="question-answer">
              <span class="answer-label">
                {{ (question.type === 'single_choice' || question.type === 'multi_choice') ? '正确答案：' : '参考答案：' }}
              </span>
              <span class="answer-text">{{ question.answer }}</span>
            </div>
            <div v-if="question.analysis" class="question-analysis">
              <span class="analysis-label">解析：</span>
              <span class="analysis-text">{{ question.analysis }}</span>
            </div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 添加题目对话框 -->
    <el-dialog
      v-model="addQuestionDialogVisible"
      title="添加题目"
      width="800px"
    >
      <!-- 第一步：选择题库 -->
      <div class="add-question-section">
        <div class="section-title">
          <span class="step-number">1</span>
          <span class="step-text">选择题库</span>
        </div>
        <el-select
          v-model="selectedBankId"
          placeholder="请选择题库"
          style="width: 100%"
          @change="handleBankChange"
        >
          <el-option
            v-for="bank in questionBanks"
            :key="bank.id"
            :label="`${bank.name} (${bank.question_count || 0}题)`"
            :value="bank.id"
          />
        </el-select>
      </div>

      <!-- 第二步：选择题目 -->
      <div v-if="selectedBankId" class="add-question-section">
        <div class="section-header">
          <div class="section-title">
            <span class="step-number">2</span>
            <span class="step-text">选择题目</span>
          </div>
          <div class="selection-info">
            <el-tag size="small">已选 {{ selectedQuestionIds.length }} 题</el-tag>
            <el-button size="small" link @click="handleSelectAll">全选</el-button>
          </div>
        </div>

        <div v-loading="bankQuestionsLoading" class="questions-selection-list">
          <div v-if="bankQuestions.length === 0" class="empty-bank-questions">
            该题库暂无可添加的题目
          </div>
          <div v-else>
            <div
              v-for="question in bankQuestions.filter(q => q.description || q.options?.length || q.answer)"
              :key="question.id"
              :class="[
                'question-selection-item',
                {
                  'question-item-disabled': isQuestionInExam(question.id!),
                  'objective-question': question.type === 'short_answer' || question.type === 'code'
                }
              ]"
            >
              <div class="question-selection-row">
                <el-checkbox
                  :model-value="selectedQuestionIds.includes(question.id!)"
                  :disabled="isQuestionInExam(question.id!)"
                  @change="handleQuestionCheckboxChange(question.id!, $event)"
                  class="question-checkbox"
                >
                  <div class="question-preview">
                    <div class="question-preview-header">
                      <div class="question-preview-content" :title="question.description">{{ question.description }}</div>
                      <el-tag v-if="isQuestionInExam(question.id!)" size="small" type="info" class="question-selected-tag">已选</el-tag>
                    </div>
                    <div v-if="question.options" class="question-preview-options">
                      <div
                        v-for="(opt, idx) in question.options"
                        :key="idx"
                        class="preview-option"
                        :class="{
                          'correct-option': (question.type === 'single_choice' || question.type === 'multi_choice')
                                            && question.answer?.split(/[,，]/).map(a => a.trim()).includes(String.fromCharCode(65 + idx))
                        }"
                        :title="opt"
                      >
                        <span class="option-label">{{ String.fromCharCode(65 + idx) }}.</span>
                        <span class="option-text">{{ truncateText(opt, 20) }}</span>
                      </div>
                    </div>
                    <!-- 所有题型都显示参考答案摘要 -->
                    <div v-if="question.answer" class="question-preview-answer">
                      <span class="answer-label">
                        {{ (question.type === 'single_choice' || question.type === 'multi_choice') ? '正确答案：' : '参考答案：' }}
                      </span>
                      <span class="answer-text" :title="question.answer">{{ truncateText(question.answer, 50) }}</span>
                    </div>
                  </div>
                </el-checkbox>
                <div class="question-point-input">
                  <span class="point-label">分值</span>
                  <el-input-number
                    v-model="questionPoints[question.id!]"
                    :min="1"
                    :max="100"
                    :disabled="isQuestionInExam(question.id!)"
                    size="small"
                    :controls-position="'right'"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="addQuestionDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="saving"
          :disabled="selectedQuestionIds.length === 0"
          @click="handleAddQuestions"
        >
          添加 ({{ selectedQuestionIds.length }})
        </el-button>
      </template>
    </el-dialog>

    <!-- 编辑考试信息对话框 -->
    <el-dialog
      v-model="editExamDialogVisible"
      title="编辑考试信息"
      width="600px"
    >
      <el-form label-width="100px">
        <el-form-item label="考试名称" required>
          <el-input v-model="editExamForm.exam_name" placeholder="请输入考试名称" />
        </el-form-item>
        <el-form-item label="学期" required>
          <el-input v-model="editExamForm.semester" placeholder="请输入学期，如：2024-2025-1" />
        </el-form-item>
        <el-form-item label="考试科目" required>
          <el-input v-model="editExamForm.subject" placeholder="请输入考试科目" />
        </el-form-item>
        <el-form-item label="所属班级" required>
          <el-input v-model="editExamForm.class_name" placeholder="请输入班级名称" />
        </el-form-item>
        <el-form-item label="开始时间" required>
          <el-date-picker
            v-model="editExamForm.start_time"
            type="datetime"
            placeholder="请选择开始时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker
            v-model="editExamForm.end_time"
            type="datetime"
            placeholder="请选择结束时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="考试时限" required>
          <el-input-number
            v-model="editExamForm.limit_time"
            :min="1"
            :max="600"
            placeholder="请输入考试时限"
            :controls-position="'right'"
            style="width: 100%"
          />
          <span style="margin-left: 8px; color: #909399">分钟</span>
        </el-form-item>
        <el-form-item label="总分" required>
          <el-input-number
            v-model="editExamForm.total_points"
            :min="1"
            :max="1000"
            placeholder="请输入总分"
            :controls-position="'right'"
            style="width: 100%"
          />
          <span style="margin-left: 8px; color: #909399">分</span>
        </el-form-item>
        <el-form-item label="考试描述">
          <el-input
            v-model="editExamForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入考试描述"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editExamDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="handleSaveExam"
        >
          保存
        </el-button>
      </template>
    </el-dialog>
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

.page-title {
  font-size: 24px;
  font-weight: 600;
  color: #333;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.info-card,
.questions-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.card-title {
  font-size: 16px;
  font-weight: 500;
  color: #409eff;
}

.card-header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.empty-questions {
  padding: 40px 0;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.question-item {
  background-color: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #ebeef5;
  transition: all 0.2s;
}

.question-item-selected {
  background-color: #fff0f0;
  border-color: #f8caca;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.question-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.question-number {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.question-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.question-content {
  font-size: 14px;
  color: #303133;
  line-height: 1.6;
  margin-bottom: 12px;
  padding: 12px;
  background-color: #fff;
  border-radius: 6px;
}

.question-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.option-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background-color: #fff;
  border-radius: 6px;
}

.option-label {
  min-width: 24px;
  font-weight: 600;
  color: #606266;
}

.option-text {
  flex: 1;
  color: #303133;
  font-size: 14px;
}

.question-analysis {
  margin-top: 12px;
  padding: 10px 12px;
  background-color: #e8f4fd;
  border-radius: 6px;
  font-size: 13px;
}

.analysis-label {
  font-weight: 600;
  color: #409eff;
}

.analysis-text {
  color: #606266;
}

/* 正确答案高亮样式 */
.option-item.correct-option {
  background-color: #ffebee;
  border-color: #ef9a9a;
}

.option-item.correct-option .option-label {
  color: #c62828;
}

/* 答案显示样式 */
.question-answer {
  margin-top: 12px;
  padding: 10px 12px;
  background-color: #f0f9ff;
  border-radius: 6px;
  font-size: 13px;
  border-left: 3px solid #409eff;
}

.question-answer .answer-label {
  font-weight: 600;
  color: #409eff;
}

.question-answer .answer-text {
  color: #606266;
}

/* 添加题目对话框样式 */
.add-question-section {
  margin-bottom: 24px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
  margin-bottom: 12px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background-color: #409eff;
  color: #fff;
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}

.step-text {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.selection-info {
  display: flex;
  gap: 8px;
  align-items: center;
}

.questions-selection-list {
  max-height: 400px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 16px;
  background-color: #fafafa;
}

.questions-selection-list::-webkit-scrollbar {
  width: 6px;
}

.questions-selection-list::-webkit-scrollbar-thumb {
  background-color: #dcdfe6;
  border-radius: 3px;
}

.empty-bank-questions {
  text-align: center;
  padding: 40px 0;
  color: #909399;
  font-size: 14px;
}

/* 题目选择项 - 固定尺寸 */
.question-selection-item {
  margin-bottom: 24px;
  background-color: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  transition: all 0.2s;
  padding: 0;
  overflow: hidden;
}

.question-selection-item:last-child {
  margin-bottom: 0;
}

.question-selection-item.question-item-disabled {
  background-color: #f5f5f5;
  border-color: #e0e0e0;
  opacity: 0.8;
}

.question-selection-item.question-item-disabled:hover {
  background-color: #f5f5f5;
}

.question-selection-item:hover:not(.question-item-disabled) {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

/* 题目选择行样式 */
.question-selection-row {
  display: flex;
  align-items: flex-start;
  gap: 30px;
  padding: 90px;
}

.question-checkbox {
  flex: 1;
  min-width: 0;
}

/* 分值输入框 */
.question-point-input {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  width: 60px;
  margin-top: 4px;
}

.question-point-input :deep(.el-input-number) {
  width: 70px;
}

.question-point-input :deep(.el-input__inner) {
  padding: 4px;
  text-align: center;
}

.point-label {
  font-size: 12px;
  color: #909399;
  font-weight: 500;
}

/* 题目预览样式 */
.question-preview {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.question-preview-header {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  width: 100%;
}

.question-preview-content {
  flex: 1;
  min-width: 0;
  font-size: 14px;
  font-weight: 600;
  color: #333;
  line-height: 1.6;
  padding: 12px;
  background-color: #f9f9f9;
  border-radius: 4px;
  border: 1px solid #e0e0e0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  word-break: break-word;
  min-height: 44px;
}

.question-selected-tag {
  flex-shrink: 0;
  align-self: flex-start;
}

/* 选项区域 - 横向排列 */
.question-preview-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 4px;
}

.preview-option {
  display: inline-flex;
  align-items: flex-start;
  gap: 4px;
  font-size: 13px;
  color: #606266;
  padding: 8px 12px;
  background-color: #fff;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
  line-height: 1.5;
  flex: 1 1 calc(45% - 4px);
  min-width: 200px;
  max-width: calc(50% - 4px);
  overflow: hidden;
}

.preview-option:hover {
  border-color: #409eff;
  background-color: #f0f9ff;
}

.preview-option.correct-option {
  background-color: #ffebee;
  border-color: #ef9a9a;
}

.preview-option.correct-option .option-label {
  color: #c62828;
}

.preview-option .option-label {
  flex-shrink: 0;
  font-weight: 600;
  color: #409eff;
  margin-top: 1px;
}

.preview-option .option-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  word-break: break-word;
}

/* 主观题参考答案 */
.question-preview-answer {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 10px 12px;
  background-color: #f0f9ff;
  border-radius: 4px;
  border-left: 3px solid #409eff;
  line-height: 1.5;
  margin-top: 4px;
  overflow: hidden;
}

.answer-label {
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 600;
  color: #409eff;
}

.answer-text {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  word-break: break-word;
}

:deep(.el-checkbox__label) {
  width: 100%;
  padding-left: 8px;
}
</style>