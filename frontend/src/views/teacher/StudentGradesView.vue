<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Search } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import type { StudentGrade, GradeStatistics, GradeFilterRequest, ClassExam } from '@/types'

// 成绩列表数据
const grades = ref<StudentGrade[]>([])
const loading = ref(false)

// 统计数据
const statistics = ref<GradeStatistics>({
  average_score: 0,
  pass_rate: 0,
  excellence_rate: 0,
  total_count: 0
})

const statisticsLoading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0
})

// 筛选条件
const filter = reactive<GradeFilterRequest>({
  class_name: '',
  exam_name: '',  // 用于显示考试名称
  semester: '',
  sort_by: 'score_desc'
})

// 班级考试列表（用于动态填充考试名称下拉框）
const classExams = ref<ClassExam[]>([])

// 下拉选项
const classOptions = ref([
  { label: '22计科一班', value: '22计科一班' },
  { label: '22计科二班', value: '22计科二班' },
  { label: '22软工一班', value: '22软工一班' },
  { label: '22软工二班', value: '22软工二班' }
])

// 考试名称下拉选项（动态加载）
const examNameOptions = ref<ClassExam[]>([])

const semesterOptions = ref([
  { label: '2026第一学年', value: '2026第一学年' },
  { label: '2026第二学年', value: '2026第二学年' },
  { label: '2025第一学年', value: '2025第一学年' },
  { label: '2025第二学年', value: '2025第二学年' },
  { label: '2024第一学年', value: '2024第一学年' }
])


const sortOptions = ref([
  { label: '成绩从高到低', value: 'score_desc' },
  { label: '成绩从低到高', value: 'score_asc' },
  { label: '按学号排序', value: 'student_id' }
])

// 根据班级获取考试列表
const fetchClassExams = async (className: string | undefined) => {
  if (!className) {
    examNameOptions.value = []
    filter.exam_name = ''
    return
  }
  try {
    const response = await teacherApi.getClassExams(className)
    classExams.value = response
    // 更新考试名称下拉选项
    examNameOptions.value = response
  } catch (error) {
    console.error('获取班级考试列表失败', error)
    examNameOptions.value = []
  }
}

// 监听班级选择变化，自动获取该班级的考试列表
watch(() => filter.class_name, (newVal) => {
  fetchClassExams(newVal)
  // 重置考试选择
  filter.exam_name = ''
})

// 获取成绩列表
const fetchGrades = async () => {
  loading.value = true
  try {
    const response = await teacherApi.getStudentGrades({
      ...filter,
      page: pagination.page,
      page_size: pagination.page_size
    })
    grades.value = response.items
    pagination.total = response.total
  } catch (error) {
    ElMessage.error('获取成绩列表失败')
  } finally {
    loading.value = false
  }
}

// 获取统计数据
const fetchStatistics = async () => {
  statisticsLoading.value = true
  try {
    // 构建请求参数
    const params: any = {
      class_name: filter.class_name || undefined,
      semester: filter.semester || undefined
    }

    // 如果用户选择了考试，需要同时提供 exam_id 和 exam_name
    if (filter.exam_name) {
      // filter.exam_name 存储的是选中的 exam_name（字符串）
      params.exam_name = filter.exam_name
      // 从 classExams 中查找对应的 exam_id
      const selectedExam = classExams.value.find(exam => exam.exam_name === filter.exam_name)
      if (selectedExam) {
        params.exam_id = selectedExam.exam_id
      }
    }

    const response = await teacherApi.getGradeStatistics(params)
    statistics.value = response
  } catch (error) {
    ElMessage.error('获取统计数据失败')
  } finally {
    statisticsLoading.value = false
  }
}

// 应用筛选
const applyFilter = () => {
  pagination.page = 1
  fetchGrades()
  fetchStatistics()
}

// 重置筛选
const resetFilter = () => {
  filter.class_name = ''
  filter.exam_name = ''
  filter.semester = ''
  filter.sort_by = 'score_desc'
  examNameOptions.value = []
  pagination.page = 1
  fetchGrades()
  fetchStatistics()
}

// 分页改变
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchGrades()
}

// 导出成绩
const exportGrades = async () => {
  try {
    const response = await teacherApi.exportStudentGrades(filter)
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `学生成绩_${filter.class_name || '全部'}.xlsx`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

// 查看学生详情
const viewStudentDetail = (grade: StudentGrade) => {
  ElMessage.info(`查看 ${grade.student_name} 的详细成绩`)
}

// 计算表格行的样式
const tableRowClassName = ({ row }: { row: StudentGrade }) => {
  if (row.score >= 90) return 'excellence-row'
  if (row.score < 60) return 'fail-row'
  return ''
}

// 格式化百分比
const formatPercent = (value: number) => {
  return `${value.toFixed(1)}%`
}

// 成绩等级标签类型
const getScoreTagType = (score: number) => {
  if (score >= 90) return 'success'
  if (score >= 80) return 'primary'
  if (score >= 70) return 'info'
  if (score >= 60) return 'warning'
  return 'danger'
}

// 成绩等级文本
const getScoreLevel = (score: number) => {
  if (score >= 90) return '优秀'
  if (score >= 80) return '良好'
  if (score >= 70) return '中等'
  if (score >= 60) return '及格'
  return '不及格'
}

onMounted(() => {
  fetchGrades()
  fetchStatistics()
})
</script>

<template>
  <div class="student-grades-view">
    <!-- 页面标题 -->
    <h2 class="page-title">学生成绩管理</h2>

    <!-- 筛选区域 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filter" inline>
        <el-form-item label="班级">
          <el-select
            v-model="filter.class_name"
            placeholder="请选择班级"
            clearable
            style="width: 160px"
            @change="fetchClassExams($event)"
          >
            <el-option
              v-for="item in classOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="考试名称">
          <el-select
            v-model="filter.exam_name"
            placeholder="请先选择班级"
            clearable
            style="width: 160px"
            :disabled="!filter.class_name"
          >
            <el-option
              v-for="item in examNameOptions"
              :key="item.exam_id"
              :label="item.exam_name"
              :value="item.exam_name"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="学期">
          <el-select
            v-model="filter.semester"
            placeholder="请选择学期"
            clearable
            style="width: 160px"
          >
            <el-option
              v-for="item in semesterOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="排序规则">
          <el-select
            v-model="filter.sort_by"
            placeholder="请选择排序规则"
            style="width: 160px"
          >
            <el-option
              v-for="item in sortOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :icon="Search" @click="applyFilter">
            确定
          </el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 统计卡片 -->
    <div class="statistics-row">
      <el-card class="stat-card" shadow="hover">
        <div class="stat-content">
          <div class="stat-label">平均分</div>
          <div class="stat-value" :class="{ loading: statisticsLoading }">
            {{ statistics.average_score.toFixed(1) }}
          </div>
        </div>
      </el-card>

      <el-card class="stat-card" shadow="hover">
        <div class="stat-content">
          <div class="stat-label">及格率</div>
          <div class="stat-value" :class="{ loading: statisticsLoading }">
            {{ formatPercent(statistics.pass_rate) }}
          </div>
        </div>
      </el-card>

      <el-card class="stat-card" shadow="hover">
        <div class="stat-content">
          <div class="stat-label">优秀率</div>
          <div class="stat-value" :class="{ loading: statisticsLoading }">
            {{ formatPercent(statistics.excellence_rate) }}
          </div>
        </div>
      </el-card>
    </div>

    <!-- 数据表格 -->
    <el-card class="table-card" shadow="never">
      <template #header>
        <div class="table-header">
          <span class="table-title">成绩列表</span>
          <el-button type="primary" :icon="Download" @click="exportGrades">
            导出成绩
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="grades"
        :row-class-name="tableRowClassName"
        stripe
      >
        <el-table-column prop="student_id" label="学号" width="200" />
        <el-table-column prop="student_name" label="姓名" width="200" />
        <el-table-column prop="class_name" label="班级" width="200" />
        <el-table-column prop="exam_name" label="考试名称" width="200" />
        <el-table-column label="成绩" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getScoreTagType(row.score)">
              {{ row.score }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="总分" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="getScoreTagType(row.score)" effect="plain">
              {{ getScoreLevel(row.score) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="rank" label="排名" width="80" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.rank <= 3" type="warning">No.{{ row.rank }}</el-tag>
            <span v-else>{{ row.rank }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              link
              @click="viewStudentDetail(row)"
            >
              查看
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
  </div>
</template>

<style scoped>
.student-grades-view {
  height: 100%;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 24px 0;
}

.filter-card {
  margin-bottom: 20px;
}

:deep(.el-form--inline .el-form-item) {
  margin-right: 16px;
  margin-bottom: 12px;
}

.statistics-row {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
}

.stat-card {
  flex: 1;
  cursor: default;
}

.stat-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 12px;
}

.stat-value {
  font-size: 32px;
  font-weight: 600;
  color: #409eff;
}

.stat-value.loading {
  opacity: 0.5;
}

.table-card {
  margin-bottom: 24px;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-title {
  font-size: 16px;
  font-weight: 500;
  color: #409eff;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

/* 表格行样式 */
:deep(.excellence-row) {
  background-color: #f0f9ff;
}

:deep(.fail-row) {
  background-color: #fef0f0;
}

:deep(.el-table__body tr:hover > td.excellence-row),
:deep(.el-table__body tr:hover > td.fail-row) {
  background-color: inherit;
}
</style>