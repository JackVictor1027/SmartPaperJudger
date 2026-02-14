import { request } from '../client'
import type { Exam, ExamRecord, QuestionBank, QuestionBankRequest, StudentGrade, GradeStatistics, GradeFilterRequest, AnalyticsData, AnalyticsFilterRequest, CheatingRecord, PageResponse } from '@/types'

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

  // 导入考试
  importExam(formData: FormData) {
    return request.post<Exam>('/teacher/exams/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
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
  },

  // ========== 题库相关 API ==========
  // 获取题库列表
  getQuestionBanks(params?: { page?: number; page_size?: number }) {
    return request.get<PageResponse<QuestionBank>>('/teacher/question-banks/list', { params })
  },

  // 创建题库
  createQuestionBank(data: QuestionBankRequest) {
    return request.post<QuestionBank>('/teacher/question-banks/create', data)
  },

  // 更新题库
  updateQuestionBank(bankId: number, data: QuestionBankRequest) {
    return request.put<QuestionBank>(`/teacher/question-banks/${bankId}`, data)
  },

  // 删除题库
  deleteQuestionBank(bankId: number) {
    return request.delete(`/teacher/question-banks/${bankId}`)
  },

  // 批量删除题库
  batchDeleteQuestionBanks(bankIds: number[]) {
    return request.post('/teacher/question-banks/batch-delete', { ids: bankIds })
  },

  // 导入题库
  importQuestionBank(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return request.post<QuestionBank>('/teacher/question-banks/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  // ========== 学生成绩相关 API ==========
  // 获取学生成绩列表
  getStudentGrades(params?: GradeFilterRequest & { page?: number; page_size?: number }) {
    return request.get<PageResponse<StudentGrade>>('/teacher/student-grades', { params })
  },

  // 获取成绩统计
  getGradeStatistics(params?: GradeFilterRequest) {
    return request.get<GradeStatistics>('/teacher/student-grades/statistics', { params })
  },

  // 导出成绩
  exportStudentGrades(params?: GradeFilterRequest) {
    return request.get('/teacher/student-grades/export', {
      params,
      responseType: 'blob'
    })
  },

  // ========== 数据统计相关 API ==========
  // 获取数据统计
  getAnalytics(params?: AnalyticsFilterRequest) {
    return request.get<AnalyticsData>('/teacher/analytics', { params })
  },

  // ========== 作弊监测相关 API ==========
  // 获取作弊记录列表
  getCheatingRecords(params?: { page?: number; page_size?: number; exam_id?: number }) {
    return request.get<PageResponse<CheatingRecord>>('/teacher/cheating-records', { params })
  },

  // 删除作弊记录
  deleteCheatingRecord(recordId: number) {
    return request.delete(`/teacher/cheating-records/${recordId}`)
  },

  // 处理申诉
  handleAppeal(recordId: number, approved: boolean, reason: string) {
    return request.post(`/teacher/cheating-records/${recordId}/appeal`, { approved, reason })
  }
}
