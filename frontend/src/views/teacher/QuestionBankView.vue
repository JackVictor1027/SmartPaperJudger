<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload, Delete, Edit } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import type { QuestionBank, QuestionBankRequest } from '@/types'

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
  name: '',
  description: ''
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
    questionBanks.value = response.data.items
    pagination.total = response.data.total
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
  dialogVisible.value = true
}

// 打开编辑对话框
const openEditDialog = (bank: QuestionBank) => {
  dialogMode.value = 'edit'
  dialogTitle.value = '编辑题库'
  form.name = bank.name
  form.description = bank.description
  currentEditId.value = bank.id
  dialogVisible.value = true
}

// 提交表单
const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      try {
        if (dialogMode.value === 'create') {
          await teacherApi.createQuestionBank(form)
          ElMessage.success('创建成功')
        } else {
          await teacherApi.updateQuestionBank(currentEditId.value!, form)
          ElMessage.success('更新成功')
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
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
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
</style>