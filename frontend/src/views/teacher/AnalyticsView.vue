<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, TrendCharts, User, DataLine, CircleCheck } from '@element-plus/icons-vue'
import { teacherApi } from '@/api/modules/teacher'
import {ExamOption,AnalyticsData} from '@/types'

// 统计数据
const analyticsData = ref<AnalyticsData>({
  overview: {
    total_exams: 0,
    total_students: 0,
    average_score: 0,
    pass_rate: 0
  },
  score_distribution: [],
  score_trend: [],
  question_accuracy: [],
  class_participation: []
})

const loading = ref(false)
const examLoading = ref(false)

// 筛选条件
const filter = reactive<{
  class_name: string
  semester: string
  exam_id: number | null
}>({
  class_name: '',
  semester: '',
  exam_id: null
})

// 下拉选项
const classOptions = ref([
  { label: '22计科一班', value: '22计科一班' },
  { label: '22计科二班', value: '22计科二班' },
  { label: '22软工一班', value: '22软工一班' },
  { label: '22软工二班', value: '22软工二班' }
])

const semesterOptions = ref([
  { label: '2026第一学年', value: '2026第一学年' },
  { label: '2026第二学年', value: '2026第二学年' },
  { label: '2025第一学年', value: '2025第一学年' },
  { label: '2025第二学年', value: '2025第二学年' }
])

// 考试选项列表
const examOptions = ref<ExamOption[]>([])

// 获取已完成考试列表
const fetchExamList = async () => {
  if (!filter.class_name || !filter.semester) {
    examOptions.value = []
    filter.exam_id = null
    return
  }

  examLoading.value = true
  try {
    const response = await teacherApi.getAnalyticsExams({
      class_name: filter.class_name,
      semester: filter.semester
    })
    examOptions.value = response
    // 默认选择第一场考试
    if (response.length > 0) {
      filter.exam_id = response[0].id
    } else {
      filter.exam_id = null
    }
  } catch (error) {
    ElMessage.error('获取考试列表失败')
    examOptions.value = []
    filter.exam_id = null
  } finally {
    examLoading.value = false
  }
}

// 获取统计数据
const fetchAnalytics = async () => {
  if (!filter.exam_id) {
    // 没有选择考试时，返回空数据
    analyticsData.value = {
      overview: {
        total_exams: 0,
        total_students: 0,
        average_score: 0,
        pass_rate: 0
      },
      score_distribution: [],
      score_trend: [],
      question_accuracy: [],
      class_participation: []
    }
    maxDistribution.value = 0
    return
  }

  loading.value = true
  try {
    const response = await teacherApi.getAnalytics({
      exam_id: filter.exam_id
    })
    analyticsData.value = response
    // 更新最大分布值
    updateMaxDistribution()
  } catch (error) {
    ElMessage.error('获取统计数据失败')
  } finally {
    loading.value = false
  }
}

// 应用筛选
const applyFilter = () => {
  fetchAnalytics()
}

// 重置筛选
const resetFilter = () => {
  filter.class_name = ''
  filter.semester = ''
  filter.exam_id = null
  examOptions.value = []
  analyticsData.value = {
    overview: {
      total_exams: 0,
      total_students: 0,
      average_score: 0,
      pass_rate: 0
    },
    score_distribution: [],
    score_trend: [],
    question_accuracy: [],
    class_participation: []
  }
  maxDistribution.value = 0
}

// 格式化百分比
const formatPercent = (value: number) => {
  return `${value.toFixed(1)}%`
}

// 获取分数分布条宽度
const getDistributionBarWidth = (count: number, max: number) => {
  return `${(count / max) * 100}%`
}

// 获取分数分布颜色
const getDistributionColor = (range: string) => {
  if (range.startsWith('90-')) return '#67c23a'
  if (range.startsWith('80-')) return '#409eff'
  if (range.startsWith('70-')) return '#e6a23c'
  if (range.startsWith('60-')) return '#f56c6c'
  return '#909399'
}

// 获取最大分布数量
const maxDistribution = ref(0)

// 更新最大分布值
const updateMaxDistribution = () => {
  if (analyticsData.value.score_distribution.length > 0) {
    maxDistribution.value = Math.max(...analyticsData.value.score_distribution.map(d => d.count))
  } else {
    maxDistribution.value = 0
  }
}

// 监听班级和学期变化，自动获取考试列表
watch([() => filter.class_name, () => filter.semester], () => {
  fetchExamList()
})

// 监听选择的考试变化，自动获取统计数据
watch(() => filter.exam_id, () => {
  fetchAnalytics()
})

// 格式化考试选项显示
const formatExamLabel = (exam: ExamOption) => {
  const date = exam.start_time ? new Date(exam.start_time).toLocaleDateString() : ''
  return `${exam.exam_name} (${exam.subject})${date ? ' - ' + date : ''}`
}

onMounted(() => {
  // 不在挂载时自动获取数据，等待用户选择班级和学期
})
</script>

<template>
  <div class="analytics-view">
    <!-- 页面标题 -->
    <h2 class="page-title">数据统计与分析</h2>

    <!-- 筛选区域 -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filter" inline>
        <el-form-item label="班级">
          <el-select
            v-model="filter.class_name"
            placeholder="请选择班级"
            clearable
            style="width: 160px"
          >
            <el-option
              v-for="item in classOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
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

        <el-form-item label="考试">
          <el-select
            v-model="filter.exam_id"
            placeholder="请先选择班级和学期"
            clearable
            :loading="examLoading"
            :disabled="!filter.class_name || !filter.semester"
            style="width: 280px"
          >
            <el-option
              v-for="item in examOptions"
              :key="item.id"
              :label="formatExamLabel(item)"
              :value="item.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :icon="Search" @click="applyFilter" :disabled="!filter.exam_id">
            刷新
          </el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 提示信息 -->
    <el-alert
      v-if="!filter.class_name || !filter.semester"
      title="请先选择班级和学期查看数据"
      type="info"
      :closable="false"
      show-icon
      style="margin-bottom: 20px"
    />
    <el-alert
      v-else-if="examOptions.length === 0 && !examLoading"
      title="该班级在该学期没有已完成的考试"
      type="warning"
      :closable="false"
      show-icon
      style="margin-bottom: 20px"
    />

    <!-- 统计概览卡片 -->
    <div class="overview-cards">
      <el-card class="overview-card" shadow="hover">
        <div class="overview-content">
          <div class="overview-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%)">
            <el-icon :size="28"><TrendCharts /></el-icon>
          </div>
          <div class="overview-info">
            <div class="overview-label">考试总数</div>
            <div class="overview-value">{{ analyticsData.overview.total_exams }}</div>
          </div>
        </div>
      </el-card>

      <el-card class="overview-card" shadow="hover">
        <div class="overview-content">
          <div class="overview-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%)">
            <el-icon :size="28"><User /></el-icon>
          </div>
          <div class="overview-info">
            <div class="overview-label">学生人数</div>
            <div class="overview-value">{{ analyticsData.overview.total_students }}</div>
          </div>
        </div>
      </el-card>

      <el-card class="overview-card" shadow="hover">
        <div class="overview-content">
          <div class="overview-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)">
            <el-icon :size="28"><DataLine /></el-icon>
          </div>
          <div class="overview-info">
            <div class="overview-label">平均分</div>
            <div class="overview-value">{{ analyticsData.overview.average_score.toFixed(1) }}</div>
          </div>
        </div>
      </el-card>

      <el-card class="overview-card" shadow="hover">
        <div class="overview-content">
          <div class="overview-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)">
            <el-icon :size="28"><CircleCheck /></el-icon>
          </div>
          <div class="overview-info">
            <div class="overview-label">及格率</div>
            <div class="overview-value">{{ formatPercent(analyticsData.overview.pass_rate) }}</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 图表区域 -->
    <div class="charts-row">
      <!-- 成绩分布 -->
      <el-card class="chart-card" shadow="never">
        <template #header>
          <span class="chart-title">成绩分布</span>
        </template>
        <div class="distribution-chart">
          <div
            v-for="(item, index) in analyticsData.score_distribution"
            :key="index"
            class="distribution-item"
          >
            <div class="distribution-label">{{ item.range }}分</div>
            <div class="distribution-bar-container">
              <div
                class="distribution-bar"
                :style="{
                  width: getDistributionBarWidth(item.count, maxDistribution || 1),
                  backgroundColor: getDistributionColor(item.range)
                }"
              />
            </div>
            <div class="distribution-count">{{ item.count }}人</div>
          </div>
          <div v-if="analyticsData.score_distribution.length === 0" class="empty-chart">
            暂无数据
          </div>
        </div>
      </el-card>

      <!-- 题目正确率 -->
      <el-card class="chart-card" shadow="never">
        <template #header>
          <span class="chart-title">题目正确率</span>
        </template>
        <div class="accuracy-chart">
          <div
            v-for="(item, index) in analyticsData.question_accuracy"
            :key="index"
            class="accuracy-item"
          >
            <div class="accuracy-info">
              <div class="accuracy-type">{{ item.question_type }}</div>
              <div class="accuracy-value">{{ formatPercent(item.accuracy) }}</div>
            </div>
            <el-progress
              :percentage="item.accuracy"
              :color="['#f56c6c', '#e6a23c', '#409eff', '#67c23a']"
              :show-text="false"
            />
          </div>
          <div v-if="analyticsData.question_accuracy.length === 0" class="empty-chart">
            暂无数据
          </div>
        </div>
      </el-card>
    </div>

    <div class="charts-row">
      <!-- 成绩趋势 -->
      <el-card class="chart-card half-width" shadow="never">
        <template #header>
          <span class="chart-title">成绩趋势</span>
        </template>
        <div class="trend-chart">
          <div
            v-for="(item, index) in analyticsData.score_trend"
            :key="index"
            class="trend-item"
          >
            <div class="trend-date">{{ item.date }}</div>
            <div class="trend-bar-container">
              <div
                class="trend-bar"
                :style="{
                  height: `${(item.average_score / 100) * 100}%`
                }"
              />
            </div>
            <div class="trend-score">{{ item.average_score.toFixed(1) }}</div>
          </div>
          <div v-if="analyticsData.score_trend.length === 0" class="empty-chart">
            暂无数据
          </div>
        </div>
      </el-card>

      <!-- 班级参与率 -->
      <el-card class="chart-card half-width" shadow="never">
        <template #header>
          <span class="chart-title">班级参与率</span>
        </template>
        <div class="participation-chart">
          <div
            v-for="(item, index) in analyticsData.class_participation"
            :key="index"
            class="participation-item"
          >
            <div class="participation-info">
              <div class="participation-class">{{ item.class_name }}</div>
              <div class="participation-value">{{ formatPercent(item.participation_rate) }}</div>
            </div>
            <el-progress
              :percentage="item.participation_rate"
              :color="'#409eff'"
              :show-text="false"
            />
          </div>
          <div v-if="analyticsData.class_participation.length === 0" class="empty-chart">
            暂无数据
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.analytics-view {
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

.overview-cards {
  display: flex;
  gap: 20px;
  margin-bottom: 24px;
}

.overview-card {
  flex: 1;
  cursor: default;
}

.overview-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.overview-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.overview-info {
  flex: 1;
}

.overview-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.overview-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
}

.charts-row {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
}

.chart-card {
  flex: 1;
}

.half-width {
  flex: 0.5;
  min-width: 0;
}

.chart-title {
  font-size: 16px;
  font-weight: 500;
  color: #409eff;
}

/* 成绩分布图 */
.distribution-chart {
  padding: 10px 0;
  min-height: 200px;
}

.distribution-item {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.distribution-label {
  width: 80px;
  font-size: 14px;
  color: #606266;
}

.distribution-bar-container {
  flex: 1;
  height: 24px;
  background: #f5f7fa;
  border-radius: 4px;
  overflow: hidden;
  margin: 0 12px;
}

.distribution-bar {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.distribution-count {
  width: 60px;
  text-align: right;
  font-size: 14px;
  color: #909399;
}

/* 题目正确率 */
.accuracy-chart {
  padding: 10px 0;
  min-height: 200px;
}

.accuracy-item {
  margin-bottom: 20px;
}

.accuracy-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.accuracy-type {
  font-size: 14px;
  color: #606266;
}

.accuracy-value {
  font-size: 14px;
  font-weight: 500;
  color: #409eff;
}

/* 成绩趋势图 */
.trend-chart {
  display: flex;
  justify-content: space-around;
  align-items: flex-end;
  padding: 20px 0;
  min-height: 180px;
  border-bottom: 1px solid #ebeef5;
}

.trend-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
}

.trend-date {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.trend-bar-container {
  width: 30px;
  height: 120px;
  background: #f5f7fa;
  border-radius: 4px;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
}

.trend-bar {
  width: 100%;
  background: linear-gradient(180deg, #409eff 0%, #66b1ff 100%);
  border-radius: 4px 4px 0 0;
  transition: height 0.3s ease;
}

.trend-score {
  margin-top: 8px;
  font-size: 12px;
  color: #409eff;
  font-weight: 500;
}

/* 班级参与率 */
.participation-chart {
  padding: 10px 0;
  min-height: 180px;
}

.participation-item {
  margin-bottom: 20px;
}

.participation-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.participation-class {
  font-size: 14px;
  color: #606266;
}

.participation-value {
  font-size: 14px;
  font-weight: 500;
  color: #67c23a;
}

.empty-chart {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 160px;
  color: #909399;
  font-size: 14px;
}
</style>