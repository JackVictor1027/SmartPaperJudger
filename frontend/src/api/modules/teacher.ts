import { request } from '../client'
import type { Exam, ExamRecord, PageResponse } from '@/types'

// 教师端 API
export const teacherApi = {
  // 获取教师创建的考试列表
  getExams(params?: { page?: number; page_size?: number; status?: string }) {
    return request.get<PageResponse<Exam>>('/teacher/exams', { params })
  },

  // 创建考试
  createExam(data: Partial<Exam>) {
    return request.post<Exam>('/teacher/exams', data)
  },

  // 更新考试
  updateExam(examId: number, data: Partial<Exam>) {
    return request.put<Exam>(`/teacher/exams/${examId}`, data)
  },

  // 删除考试
  deleteExam(examId: number) {
    return request.delete(`/teacher/exams/${examId}`)
  },

  // 提交阅卷结果
  submitGrading(examId: number, data: { exam_record_id: number; scores: Array<{ question_id: number; points: number }> }) {
    return request.put(`/teacher/exams/${examId}/submit`, data)
  },

  // 获取考试阅卷视图
  getExamReview(examId: number) {
    return request.get(`/teacher/exams/${examId}/review`)
  },

  // 获取考试统计分析
  getStatistics(examId: number) {
    return request.get(`/teacher/statistics?exam_id=${examId}`)
  }
}
