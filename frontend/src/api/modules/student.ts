import { request } from '../client'
import type { Exam, ExamRecord, ExamRecordWithDetails, LearningFeedback, FeedbackRecord, CheatingRecord, AppealRecord, ApiResponse } from '@/types'

// 学生端 API
export const studentApi = {
  // 获取可参加的考试列表
  getAvailableExams() {
    return request.get<Exam[]>('/student/exams')
  },

  // 获取考试详情
  getExamDetail(examId: number) {
    return request.get<Exam>(`/student/exams/${examId}`)
  },

  // 开始考试
  startExam(examId: number) {
    return request.post(`/student/exams/${examId}/start`)
  },

  // 提交考试答案
  submitExam(examId: number, data: { answers: Array<{ question_id: number; answer: string }> }) {
    return request.post(`/student/exams/${examId}/submit`, data)
  },

  // 获取考试结果
  getExamResult(examId: number) {
    return request.get(`/student/exams/${examId}/review`)
  },

  // 获取考试反馈报告
  getFeedback(examId: number) {
    return request.get<LearningFeedback>(`/student/feedback/${examId}`)
  },

  // 获取反馈记录列表
  getFeedbackRecords() {
    return request.get<{ data: FeedbackRecord[] }>('/student/feedback/records')
  },

  // 生成个性化学习反馈
  generateFeedback(examId: string) {
    return request.post(`/student/feedback/${examId}/generate`)
  },

  // 下载学习反馈PDF
  downloadFeedbackPdf(examId: string) {
    return request.get(`/student/feedback/${examId}/pdf`, { responseType: 'blob' })
  },

  // 获取考试记录列表
  getExamRecords() {
    return request.get<ExamRecordWithDetails[]>('/student/records')
  },

  // 获取作弊记录
  getCheatingRecords() {
    return request.get<CheatingRecord[]>('/student/cheats')
  },

  // 提交作弊申诉
  submitAppeal(recordId: number, reason: string) {
    return request.post<AppealRecord>(`/student/cheats/${recordId}/appeal`, { reason })
  },

  // 上报行为事件（摄像头检测、标签切换等）
  reportBehaviorEvent(data: { exam_id: number; event_type: string; details?: string }) {
    return request.post('/student/behavior-event', data)
  }
}
