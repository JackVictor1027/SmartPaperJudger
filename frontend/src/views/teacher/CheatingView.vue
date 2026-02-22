<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Delete, View } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import type { ExamOption,CheatingRecord } from '@/types'

// 作弊记录数据
const records = ref<CheatingRecord[]>([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 筛选条件
const filter = reactive({
  exam_id: undefined as number | undefined
})

// 考试选项（用于筛选）
const examOptions = ref<ExamOption[]>([])

// 详情对话框
const detailDialogVisible = ref(false)
const currentRecord = ref<CheatingRecord | null>(null)

const fetchExams = async () =>{
  try {
    const response = await teacherApi.getExams({
      page: pagination.page,
      page_size: pagination.page_size,
      ...filter
    })
    examOptions.value = response.items
    pagination.total = response.total
  } catch (error) {
    ElMessage.error('获取考试记录失败')
  } finally {
    loading.value = false
  }
}

// 获取作弊记录列表
const fetchRecords = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getCheatingRecords({
      page: pagination.page,
      page_size: pagination.page_size,
      ...filter
    })
    records.value = response.items
    pagination.total = response.total
  } catch (error) {
    ElMessage.error('获取作弊记录失败')
  } finally {
    loading.value = false
  }
}

// 分页改变
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchRecords()
}

// 查询
const handleSearch = () => {
  pagination.page = 1
  fetchRecords()
}

// 重置
const handleReset = () => {
  filter.exam_id = undefined
  pagination.page = 1
  fetchRecords()
}

// 新增记录（演示功能）
const handleAdd = () => {
  ElMessage.info('新增功能暂未开放')
}

// 查看详情
const viewDetail = (record: CheatingRecord) => {
  currentRecord.value = record
  detailDialogVisible.value = true
}

// 删除记录
const handleDelete = async (record: CheatingRecord) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除这条作弊记录吗？`,
      '提示',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await teacherApi.deleteCheatingRecord(record.id)
    ElMessage.success('删除成功')
    fetchRecords()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 处理申诉
const handleAppeal = async (approved: boolean) => {
  if (!currentRecord.value) return
  try {
    const reason = approved ? '申诉通过，经核实为误判' : '申诉驳回，维持原判'
    await teacherApi.handleAppeal(currentRecord.value.id, approved, reason)
    ElMessage.success(approved ? '已通过申诉' : '已驳回申诉')
    detailDialogVisible.value = false
    fetchRecords()
  } catch (error) {
    ElMessage.error('操作失败')
  }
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

// 风险等级标签类型
const getRiskType = (type: string) => {
  const riskMap: Record<string, any> = {
    'high': 'danger',
    'medium': 'warning',
    'low': 'info',
    '答案泄露': 'danger',
    '抄袭': 'warning',
    '异常行为': 'info'
  }
  return riskMap[type] || 'info'
}

// 风险等级文本
const getRiskText = (type: string) => {
  const riskMap: Record<string, string> = {
    'high': '高风险',
    'medium': '中风险',
    'low': '低风险'
  }
  return riskMap[type] || type
}

onMounted(() => {
  fetchExams()
  fetchRecords()
})
</script>

<template>
  <div class="cheating-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2 class="page-title">作弊监测</h2>
      <div class="header-actions">
        <el-button type="primary" :icon="Search" @click="handleSearch">
          查询
        </el-button>
        <el-button type="primary" :icon="Plus" @click="handleAdd">
          新增
        </el-button>
      </div>
    </div>

    <!-- 筛选区域 -->
    <el-card class="filter-card" shadow="never">
      <el-form inline>
        <el-form-item label="考试">
          <el-select
            v-model="filter.exam_id"
            placeholder="请选择考试"
            clearable
            style="width: 200px"
          >
            <el-option
              v-for="item in examOptions"
              :key="item.exam_id"
              :label="item.exam_name"
              :value="item.exam_name"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 作弊记录表格 -->
    <el-card class="content-card" shadow="never">
      <template #header>
        <span class="card-title">作弊记录</span>
      </template>

      <el-table
        v-loading="loading"
        :data="records"
        stripe
      >
        <el-table-column prop="type" label="考试名称/类型" min-width="180">
          <template #default="{ row }">
            {{ row.description || row.type }}
          </template>
        </el-table-column>
        <el-table-column prop="student_id" label="考生ID" width="100" />
        <el-table-column prop="detected_at" label="检测时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.detected_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="type" label="风险等级" width="120">
          <template #default="{ row }">
            <el-tag :type="getRiskType(row.type)">
              {{ getRiskText(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="申诉状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.appealed" type="warning">已申诉</el-tag>
            <el-tag v-else type="info">未申诉</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              :icon="View"
              size="small"
              link
              @click="viewDetail(row)"
            >
              详情
            </el-button>
            <el-button
              type="danger"
              :icon="Delete"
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

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="作弊记录详情"
      width="500px"
    >
      <div v-if="currentRecord" class="detail-content">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="作弊类型">
            <el-tag :type="getRiskType(currentRecord.type)">
              {{ getRiskText(currentRecord.type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="考生ID">
            {{ currentRecord.student_id }}
          </el-descriptions-item>
          <el-descriptions-item label="检测时间">
            {{ formatTime(currentRecord.detected_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="详细描述">
            {{ currentRecord.description || '无详细描述' }}
          </el-descriptions-item>
          <el-descriptions-item label="申诉状态">
            <el-tag v-if="currentRecord.appealed" type="warning">已申诉</el-tag>
            <el-tag v-else type="info">未申诉</el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 证据展示 -->
        <div v-if="currentRecord.evidence" class="evidence-section">
          <div class="evidence-title">证据材料：</div>
          <div class="evidence-content">{{ currentRecord.evidence }}</div>
        </div>
      </div>

      <template #footer v-if="currentRecord && currentRecord.appealed">
        <el-button @click="handleAppeal(false)" type="danger">驳回申诉</el-button>
        <el-button @click="handleAppeal(true)" type="success">通过申诉</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.cheating-view {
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

.filter-card {
  margin-bottom: 20px;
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

.detail-content {
  padding: 10px 0;
}

.evidence-section {
  margin-top: 20px;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
}

.evidence-title {
  font-size: 14px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 10px;
}

.evidence-content {
  font-size: 14px;
  color: #303133;
  line-height: 1.6;
  white-space: pre-wrap;
}
</style>
