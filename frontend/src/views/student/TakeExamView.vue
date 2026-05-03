<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { studentApi } from '@/api/modules/student'
import type { Exam } from '@/types'
import * as faceapi from 'face-api.js'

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

// ==================== 摄像头人脸检测 ====================

const webcamVideo = ref<HTMLVideoElement | null>(null)
const webcamActive = ref(false)
const webcamError = ref('')
const webcamModelsLoaded = ref(false)
let detectionTimer: ReturnType<typeof setInterval> | null = null
let lastReportTime = 0  // 上次上报时间戳，用于冷却期
let consecutiveAnomalyCount = 0  // 连续异常计数
let stream: MediaStream | null = null

// 加载 face-api.js 模型
const loadFaceModels = async () => {
  try {
    const MODEL_URL = '/models'
    await faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL)
    await faceapi.nets.faceLandmark68Net.loadFromUri(MODEL_URL)
    webcamModelsLoaded.value = true
    console.log('[摄像头监控] 模型加载成功')
  } catch (err) {
    console.error('[摄像头监控] 模型加载失败:', err)
    webcamError.value = '监控模型加载失败'
  }
}

// 启动摄像头
const startWebcam = async () => {
  if (!navigator.mediaDevices?.getUserMedia) {
    webcamError.value = '浏览器不支持摄像头访问'
    return
  }

  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 320, height: 240, facingMode: 'user' }
    })
    if (webcamVideo.value) {
      webcamVideo.value.srcObject = stream
      await webcamVideo.value.play()
      webcamActive.value = true
      console.log('[摄像头监控] 摄像头已启动')
    }
  } catch (err: any) {
    console.warn('[摄像头监控] 无法访问摄像头:', err.message)
    webcamError.value = '无法访问摄像头，考试仍可继续'
  }
}

// 停止摄像头
const stopWebcam = () => {
  if (detectionTimer) {
    clearInterval(detectionTimer)
    detectionTimer = null
  }
  if (stream) {
    stream.getTracks().forEach(track => track.stop())
    stream = null
  }
  webcamActive.value = false
  console.log('[摄像头监控] 摄像头已停止')
}

// 估算头部偏航角 (yaw)
// 基于左右眼中心与鼻尖的水平偏移比例
const estimateHeadYaw = (landmarks: faceapi.FaceLandmarks68): number => {
  const positions = landmarks.positions

  // 左眼中心 (点 36-41)
  const leftEyeX = (positions[36].x + positions[39].x) / 2
  const leftEyeY = (positions[36].y + positions[39].y) / 2

  // 右眼中心 (点 42-47)
  const rightEyeX = (positions[42].x + positions[45].x) / 2
  const rightEyeY = (positions[42].y + positions[45].y) / 2

  // 鼻尖 (点 30)
  const noseTip = positions[30]

  // 两眼中心
  const eyeCenterX = (leftEyeX + rightEyeX) / 2

  // 两眼间距
  const eyeDistance = Math.sqrt(
    Math.pow(rightEyeX - leftEyeX, 2) + Math.pow(rightEyeY - leftEyeY, 2)
  )

  if (eyeDistance < 1) return 0

  // 鼻尖相对于两眼中心的水平偏移比例
  const offsetRatio = (noseTip.x - eyeCenterX) / eyeDistance

  // 将偏移比例映射为近似角度（经验值，比例 * ~60°）
  // 注意：镜像翻转后，正值表示向右偏，负值表示向左偏
  const yawDeg = offsetRatio * 60

  return yawDeg
}

// 运行人脸检测循环
const runFaceDetection = () => {
  if (detectionTimer) clearInterval(detectionTimer)

  detectionTimer = setInterval(async () => {
    if (!webcamVideo.value || !webcamActive.value || !webcamModelsLoaded.value) return

    try {
      const detections = await faceapi
        .detectAllFaces(webcamVideo.value, new faceapi.TinyFaceDetectorOptions())
        .withFaceLandmarks()

      if (detections.length === 0) {
        // 无人脸
        consecutiveAnomalyCount++
        if (consecutiveAnomalyCount % 3 === 0) {
          reportFaceEvent('no_face', '摄像头未检测到人脸')
        }
      } else {
        // 检测到人脸，计算头部姿态
        const landmarks = detections[0].landmarks
        const yaw = estimateHeadYaw(landmarks)

        if (Math.abs(yaw) > 25) {
          consecutiveAnomalyCount++
          if (consecutiveAnomalyCount % 3 === 0) {
            reportFaceEvent('face_away', `脸部偏离角度: ${yaw.toFixed(1)}°`)
          }
        } else {
          // 正常状态，重置计数
          consecutiveAnomalyCount = 0
        }
      }
    } catch (err) {
      console.warn('[摄像头监控] 检测出错:', err)
    }
  }, 1500)  // 每1.5秒检测一次
}

// 上报人脸事件（带5秒冷却期）
const reportFaceEvent = async (eventType: string, detail: string) => {
  const now = Date.now()
  if (now - lastReportTime < 5000) return  // 5秒冷却期
  lastReportTime = now

  try {
    await studentApi.reportBehaviorEvent({
      exam_id: examId.value,
      event_type: eventType,
      details: detail
    })
    console.log(`[摄像头监控] 已上报事件: ${eventType} - ${detail}`)
  } catch (err) {
    console.warn('[摄像头监控] 上报事件失败:', err)
  }
}

// 监听考试状态，自动启停摄像头
watch(examStatus, async (status) => {
  if (status?.canAnswer) {
    // 考试进行中，启动摄像头
    if (!webcamModelsLoaded.value) {
      await loadFaceModels()
    }
    await startWebcam()
    if (webcamActive.value) {
      runFaceDetection()
    }
  } else {
    // 考试结束或未开始，停止摄像头
    stopWebcam()
  }
})

// 组件卸载时清理
onUnmounted(() => {
  stopWebcam()
})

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

    <!-- 摄像头监控浮窗 -->
    <div v-if="examStatus?.canAnswer" class="webcam-floating">
      <div class="webcam-header">
        <span class="webcam-title">考试监控</span>
        <span class="webcam-status" :class="{ active: webcamActive, error: !!webcamError }">
          {{ webcamError ? '异常' : webcamActive ? '监控中' : '初始化中...' }}
        </span>
      </div>
      <div class="webcam-body">
        <video
          ref="webcamVideo"
          class="webcam-video"
          autoplay
          muted
          playsinline
        ></video>
        <div v-if="webcamError" class="webcam-error-overlay">
          <span>{{ webcamError }}</span>
        </div>
      </div>
    </div>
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

/* 摄像头浮窗 */
.webcam-floating {
  position: fixed;
  bottom: 20px;
  right: 20px;
  width: 260px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  z-index: 999;
}

.webcam-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  background: #f5f7fa;
  border-bottom: 1px solid #ebeef5;
}

.webcam-title {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
}

.webcam-status {
  font-size: 11px;
  color: #909399;
}

.webcam-status.active {
  color: #67C23A;
}

.webcam-status.error {
  color: #F56C6C;
}

.webcam-body {
  position: relative;
  width: 100%;
  height: 180px;
  background: #000;
}

.webcam-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transform: scaleX(-1);
}

.webcam-error-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.7);
  color: #e6e6e6;
  font-size: 12px;
  text-align: center;
  padding: 12px;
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