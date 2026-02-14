<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload, Delete, Edit, CirclePlus } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import {useUserStore} from '@/stores/user.ts'
import type { QuestionBank, QuestionBankRequest, QuestionForm } from '@/types'
import { QuestionType as QType } from '@/types'

// 拿到用户的localStorage
const userStore = useUserStore()

// 题库列表数据
const questionBanks = ref<QuestionBank[]>([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 选中的题库 ID
const selectedIds = ref<number[]>([])

// 创建/编辑题库对话框
const dialogVisible = ref(false)
const dialogMode = ref<'create' | 'edit'>('create')
const dialogTitle = ref('创建题库')
const currentEditId = ref<number | null>(null)

// 题库表单
const form = reactive<QuestionBankRequest>({
  author_id:userStore.userInfo.id,
  name: '',
  description: '',
  questions:[]
})

// 表单验证规则
const formRules = {
  name: [
    { required: true, message: '请输入题库名称', trigger: 'blur' },
    { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入题库描述', trigger: 'blur' },
    { min: 5, max: 200, message: '长度在 5 到 200 个字符', trigger: 'blur' }
  ]
}

const formRef = ref()

// 题目列表（在对话框中编辑）
const questions = ref<QuestionForm[]>([])
const editingQuestionIndex = ref<number | null>(null)

// 题目对话框
const questionDialogVisible = ref(false)
const questionDialogTitle = ref('添加题目')

// 临时题目表单（用于添加/编辑题目）
const tempQuestion = ref<QuestionForm>({
  bank_id: 0,
  type: QType.SINGLE_CHOICE,
  content: '',
  options: ['', '', '', ''],
  correct_answer: '',
  analysis: ''
})

// 导入对话框
const importDialogVisible = ref(false)
const importFile = ref<File | null>(null)
const importUploading = ref(false)

// 获取题库列表
const fetchQuestionBanks = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getQuestionBanks({
      page: pagination.page,
      page_size: pagination.page_size
    })
    questionBanks.value = response.items
    pagination.total = response.total
  } catch (error) {
    ElMessage.error('获取题库列表失败')
  } finally {
    loading.value = false
  }
}

// 分页改变
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchQuestionBanks()
}

// 打开创建对话框
const openCreateDialog = () => {
  dialogMode.value = 'create'
  dialogTitle.value = '创建题库'
  form.name = ''
  form.description = ''
  currentEditId.value = null
  questions.value = []
  dialogVisible.value = true
}

// 打开编辑对话框
const openEditDialog = async (bank: QuestionBank) => {
  dialogMode.value = 'edit'
  dialogTitle.value = '编辑题库'
  form.name = bank.name
  form.description = bank.description
  currentEditId.value = bank.id
  questions.value = []
  // TODO: 从后端加载题库中的题目
  try {
    const response = await teacherApi.getQuestions(bank.id)
    questions.value = response
  } catch (error) {
    ElMessage.error('加载题目列表失败')
  }
  dialogVisible.value = true
}

// 打开添加题目对话框
const openAddQuestionDialog = () => {
  questionDialogTitle.value = '添加题目'
  editingQuestionIndex.value = null
  // 创建新题库时 bank_id 为 0（临时值），编辑时使用 currentEditId
  const bankId = dialogMode.value === 'create' ? 0 : (currentEditId.value || 0)
  tempQuestion.value = {
    bank_id: bankId,
    type: QType.SINGLE_CHOICE,
    content: '',
    options: ['', '', '', ''],
    correct_answer: '',
    analysis: ''
  }
  questionDialogVisible.value = true
}

// 打开编辑题目对话框
const openEditQuestionDialog = (index: number) => {
  questionDialogTitle.value = '编辑题目'
  editingQuestionIndex.value = index
  tempQuestion.value = { ...questions.value[index] }
  questionDialogVisible.value = true
}

// 提交题目表单
const submitQuestionForm = () => {
  // 手动验证
  if (!tempQuestion.value.content || tempQuestion.value.content.trim().length < 2) {
    ElMessage.error('请输入题目内容（至少2个字符）')
    return
  }
  if (!tempQuestion.value.options || tempQuestion.value.options.length !== 4) {
    ElMessage.error('请设置4个选项')
    return
  }
  if (tempQuestion.value.options.some(v => !v || v.trim() === '')) {
    ElMessage.error('选项内容不能为空')
    return
  }
  if (!tempQuestion.value.correct_answer) {
    ElMessage.error('请选择正确答案')
    return
  }
  if (editingQuestionIndex.value === null) {
    questions.value.push({ ...tempQuestion.value })
    ElMessage.success('添加成功')
  } else {
    questions.value[editingQuestionIndex.value] = { ...tempQuestion.value }
    ElMessage.success('更新成功')
  }
  questionDialogVisible.value = false
}

// 删除题目
const deleteQuestion = async (index: number) => {
  const question = questions.value[index]

  // 如果题目已存在数据库中，调用后端 API 删除
  if (question.id) {
    try {
      await teacherApi.deleteQuestion(question.id)
      ElMessage.success('删除成功')
    } catch (error) {
      ElMessage.error('删除失败')
      return
    }
  } else {
    ElMessage.success('删除成功')
  }

  // 从本地列表中移除题目
  questions.value.splice(index, 1)
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      try {
        let bankId: number

        // 步骤1: 先提交题库信息（创建或更新）
        if (dialogMode.value === 'create') {
          const bankResult = await teacherApi.createQuestionBank(form)
          bankId = bankResult.id
          ElMessage.success('题库创建成功')
        } else {
          bankId = currentEditId.value!
          await teacherApi.updateQuestionBank(bankId, form)
          ElMessage.success('题库更新成功')
        }

        // 步骤2: 提交所有题目
        if (questions.value.length > 0) {
          for (const question of questions.value) {
            const questionData = { ...question, bank_id: bankId }
            if (question.id) {
              // 更新现有题目
              await teacherApi.updateQuestion(question.id, questionData)
            } else {
              // 创建新题目
              await teacherApi.createQuestion(questionData)
            }
          }
          ElMessage.success(`成功保存 ${questions.value.length} 道题目`)
        }

        dialogVisible.value = false
        fetchQuestionBanks()
      } catch (error) {
        ElMessage.error(dialogMode.value === 'create' ? '创建失败' : '更新失败')
      }
    }
  })
}

// 删除单个题库
const handleDelete = async (bank: QuestionBank) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除题库"${bank.name}"吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await teacherApi.deleteQuestionBank(bank.id)
    ElMessage.success('删除成功')
    fetchQuestionBanks()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedIds.value.length === 0) {
    ElMessage.warning('请先选择要删除的题库')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedIds.value.length} 个题库吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await teacherApi.batchDeleteQuestionBanks(selectedIds.value)
    ElMessage.success('批量删除成功')
    fetchQuestionBanks()
    selectedIds.value = []
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
}

// 打开导入对话框
const openImportDialog = () => {
  importFile.value = null
  importDialogVisible.value = true
}

// 处理文件选择
const handleFileChange = (file: File) => {
  importFile.value = file.raw
}

// 上传导入
const handleImport = async () => {
  if (!importFile.value) {
    ElMessage.warning('请先选择要导入的文件')
    return
  }
  importUploading.value = true
  try {
    await teacherApi.importQuestionBank(importFile.value)
    ElMessage.success('导入成功')
    importDialogVisible.value = false
    fetchQuestionBanks()
  } catch (error) {
    ElMessage.error('导入失败')
  } finally {
    importUploading.value = false
  }
}

// 表格选择改变
const handleSelectionChange = (selection: QuestionBank[]) => {
  selectedIds.value = selection.map(item => item.id)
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

onMounted(() => {
  fetchQuestionBanks()
})
</script>

<template>
  <div class="question-bank-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2 class="page-title">试题管理</h2>
      <div class="header-actions">
        <el-button type="primary" :icon="Plus" @click="openCreateDialog">
          创建题库
        </el-button>
        <el-button type="primary" :icon="Upload" @click="openImportDialog">
          导入题库
        </el-button>
        <el-button type="danger" :icon="Delete" @click="handleBatchDelete">
          批量删除
        </el-button>
      </div>
    </div>

    <!-- 现有题库 -->
    <el-card class="content-card" shadow="never">
      <template #header>
        <span class="card-title">现有题库</span>
      </template>

      <el-table
        v-loading="loading"
        :data="questionBanks"
        @selection-change="handleSelectionChange"
        stripe
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="name" label="题库名称" min-width="150" />
        <el-table-column prop="description" label="题库描述" min-width="250" show-overflow-tooltip />
        <el-table-column prop="author" label="题库作者" width="120" />
        <el-table-column prop="question_count" label="题目数量" width="100" align="center">
          <template #default="{ row }">
            <el-tag type="info">{{ row.question_count }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              :icon="Edit"
              size="small"
              link
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              type="danger"
              size="small"
              link
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          :page-size="pagination.page_size"
          :total="pagination.total"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 创建/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="500px"
      @close="formRef?.resetFields()"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="80px"
        label-position="left"
      >
        <el-form-item label="名称" prop="name">
          <el-input
            v-model="form.name"
            placeholder="请输入题库名称"
            maxlength="50"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="请输入题库描述"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>
      </el-form>

      <!-- 题目管理区域 -->
      <div class="questions-section">
        <div class="questions-header">
          <span class="questions-title">题目列表</span>
          <div class="questions-stats">
            <el-tag size="small">共 {{ questions.length }} 题</el-tag>
          </div>
          <el-button type="primary" :icon="CirclePlus" size="small" @click="openAddQuestionDialog">
            添加题目
          </el-button>
        </div>

        <div class="questions-list">
          <div v-if="questions.length === 0" class="empty-questions">
            暂无题目，点击"添加题目"按钮添加
          </div>
          <div v-for="(question, index) in questions" :key="index" class="question-item">
            <div class="question-header">
              <span class="question-number">第 {{ index + 1 }} 题</span>
              <div class="question-actions">
                <el-button :icon="Edit" size="small" link @click="openEditQuestionDialog(index)">
                  编辑
                </el-button>
                <el-button :icon="Delete" size="small" link type="danger" @click="deleteQuestion(index)">
                  删除
                </el-button>
              </div>
            </div>
            <div class="question-content">{{ question.content }}</div>
            <div class="question-options">
              <div v-for="(_opt, optIndex) in question.options" :key="optIndex" class="option-item">
                <span :class="['option-label', { 'option-correct': question.correct_answer === String(optIndex) }]">
                  {{ String.fromCharCode(65 + optIndex) }}.
                </span>
                <span class="option-text">{{ question.options[optIndex] }}</span>
                <el-tag v-if="question.correct_answer === String(optIndex)" size="small" type="success">
                  正确答案
                </el-tag>
              </div>
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <!-- 添加/编辑题目对话框 -->
    <el-dialog
      v-model="questionDialogVisible"
      :title="questionDialogTitle"
      width="600px"
    >
      <el-form
        :model="tempQuestion"
        label-width="100px"
        label-position="left"
      >
        <el-form-item label="题目类型" required>
          <el-tag>单选题</el-tag>
        </el-form-item>

        <el-form-item label="题目内容" required>
          <el-input
            v-model="tempQuestion.content"
            type="textarea"
            :rows="3"
            placeholder="请输入题目内容"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="选项" required>
          <div class="options-input">
            <div v-for="(_opt, index) in tempQuestion.options" :key="index" class="option-input-row">
              <span class="option-label">{{ String.fromCharCode(65 + index) }}.</span>
              <el-input
                v-model="tempQuestion.options[index]"
                :placeholder="`请输入选项${String.fromCharCode(65 + index)}`"
              />
            </div>
          </div>
        </el-form-item>

        <el-form-item label="正确答案" required>
          <el-radio-group v-model="tempQuestion.correct_answer">
            <el-radio value="0">A</el-radio>
            <el-radio value="1">B</el-radio>
            <el-radio value="2">C</el-radio>
            <el-radio value="3">D</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="解析">
          <el-input
            v-model="tempQuestion.analysis"
            type="textarea"
            :rows="3"
            placeholder="请输入题目解析（可选）"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="questionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitQuestionForm">确定</el-button>
      </template>
    </el-dialog>

    <!-- 导入对话框 -->
    <el-dialog
      v-model="importDialogVisible"
      title="导入题库"
      width="450px"
    >
      <el-upload
        drag
        :auto-upload="false"
        :on-change="handleFileChange"
        :limit="1"
        accept=".json,.xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><Upload /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            支持 JSON/Excel 格式，文件大小不超过 10MB
          </div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="importUploading"
          @click="handleImport"
        >
          导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.question-bank-view {
  height: 100%;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.content-card {
  margin-bottom: 24px;
}

.card-title {
  font-size: 16px;
  font-weight: 500;
  color: #409eff;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

:deep(.el-upload-dragger) {
  padding: 30px;
}

:deep(.el-icon--upload) {
  font-size: 48px;
  color: #409eff;
}

.el-upload__tip {
  margin-top: 10px;
  font-size: 12px;
  color: #909399;
  text-align: center;
}

/* 题目管理区域样式 */
.questions-section {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.questions-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.questions-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.questions-stats {
  margin-left: auto;
}

.questions-list {
  max-height: 400px;
  overflow-y: auto;
  padding-right: 8px;
}

.questions-list::-webkit-scrollbar {
  width: 6px;
}

.questions-list::-webkit-scrollbar-thumb {
  background-color: #dcdfe6;
  border-radius: 3px;
}

.empty-questions {
  text-align: center;
  padding: 40px 0;
  color: #909399;
  font-size: 14px;
}

.question-item {
  background-color: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.question-number {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.question-actions {
  display: flex;
  gap: 8px;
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
  transition: all 0.2s;
}

.option-item:hover {
  background-color: #ecf5ff;
}

.option-label {
  min-width: 24px;
  font-weight: 600;
  color: #606266;
}

.option-label.option-correct {
  color: #67c23a;
}

.option-text {
  flex: 1;
  color: #303133;
  font-size: 14px;
}

.options-input {
  display: flex;
  flex-direction: column;
  gap: 12px;
  width: 100%;
}

.option-input-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.option-input-row .option-label {
  min-width: 30px;
  font-weight: 600;
  color: #606266;
}
</style>