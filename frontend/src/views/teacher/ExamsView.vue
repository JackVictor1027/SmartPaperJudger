<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload, Delete, Edit, View, Reading } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import type { Exam, ExamStatus } from '@/types'

const router = useRouter()

// 考试列表数据
const exams = ref<Exam[]>([])
const loading = ref(false)

// 选中的考试 ID
const selectedIds = ref<number[]>([])

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 导入对话框
const importDialogVisible = ref(false)
const importFile = ref<File | null>(null)
const importUploading = ref(false)

// 获取考试列表
const fetchExams = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getExams({
      page: pagination.page,
      page_size: pagination.page_size
    })
    exams.value = response.items
    pagination.total = response.total
  } catch (error) {
    ElMessage.error('获取考试列表失败')
  } finally {
    loading.value = false
  }
}

// 分页改变
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchExams()
}

// 新建考试
const handleCreate = () => {
  router.push('/teacher/exams/create')
}

// 导入考卷
const openImportDialog = () => {
  importFile.value = null
  importDialogVisible.value = true
}

// 处理文件选择
const handleFileChange = (file: any) => {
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
    const formData = new FormData()
    formData.append('file', importFile.value)
    await teacherApi.importExam(formData)
    ElMessage.success('导入成功')
    importDialogVisible.value = false
    fetchExams()
  } catch (error) {
    ElMessage.error('导入失败')
  } finally {
    importUploading.value = false
  }
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedIds.value.length === 0) {
    ElMessage.warning('请先选择要删除的考试')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedIds.value.length} 个考试吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    // 批量删除逻辑
    await Promise.all(selectedIds.value.map(id => teacherApi.deleteExam(id)))
    ElMessage.success('批量删除成功')
    fetchExams()
    selectedIds.value = []
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
}

// 发布考试
const handlePublish = async (exam: Exam) => {
  try {
    await ElMessageBox.confirm(
      `确定要发布考试"${exam.exam_name}"吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'info'
      }
    )
    await teacherApi.updateExam(exam.id, { status: 'published' as ExamStatus })
    ElMessage.success('发布成功')
    fetchExams()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('发布失败')
    }
  }
}

// 阅卷
const handleGrading = (exam: Exam) => {
  router.push(`/teacher/exams/${exam.id}/grading`)
}

// 查看详情
const handleView = (exam: Exam) => {
  router.push(`/teacher/exams/${exam.id}`)
}

// 编辑
const handleEdit = (exam: Exam) => {
  router.push(`/teacher/exams/${exam.id}`)
}

// 删除
const handleDelete = async (exam: Exam) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除考试"${exam.exam_name}"吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await teacherApi.deleteExam(exam.id)
    ElMessage.success('删除成功')
    fetchExams()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 表格选择改变
const handleSelectionChange = (selection: Exam[]) => {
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
    in_progress: '进行中',
    finished: '已结束',
    graded: '已阅卷'
  }
  return statusMap[status] || status
}

onMounted(() => {
  fetchExams()
})
</script>

<template>
  <div class="exam-organization-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2 class="page-title">考试组织</h2>
      <div class="header-actions">
        <el-button type="primary" :icon="Plus" @click="handleCreate">
          新建考试
        </el-button>
        <el-button type="primary" :icon="Upload" @click="openImportDialog">
          导入考卷
        </el-button>
        <el-button type="danger" :icon="Delete" @click="handleBatchDelete">
          批量删除
        </el-button>
      </div>
    </div>

    <!-- 考试记录 -->
    <el-card class="content-card" shadow="never">
      <template #header>
        <span class="card-title">考试记录</span>
      </template>

      <el-table
        v-loading="loading"
        :data="exams"
        @selection-change="handleSelectionChange"
        stripe
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="title" label="考试名称" min-width="180" >
          <template #default="{ row }">
            {{ row.exam_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="subject" label="考试科目" width="120">
          <template #default="{ row }">
            {{ row.subject || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="考试开始时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.start_time) }}
          </template>
        </el-table-column>
        <el-table-column label="考试时限" width="120">
          <template #default="{ row }">
            {{ formatDuration(row.limit_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'draft' || row.status === 'published'"
              type="success"
              size="small"
              link
              @click="handlePublish(row)"
            >
              发布
            </el-button>
            <el-button
              v-if="row.status === 'finished' || row.status === 'in_progress'"
              type="primary"
              size="small"
              link
              @click="handleGrading(row)"
            >
              <el-icon><Reading /></el-icon>
              阅卷
            </el-button>
            <el-button
                v-if="row.status === 'ongoing' || row.status === 'finished'"
              type="primary"
              size="small"
              link
              @click="handleView(row)"
            >
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button
                v-if="row.status === 'draft'"
              type="primary"
              size="small"
              link
              @click="handleEdit(row)"
            >
              <el-icon><Edit /></el-icon>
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

    <!-- 导入对话框 -->
    <el-dialog
      v-model="importDialogVisible"
      title="导入考卷"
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
.exam-organization-view {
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