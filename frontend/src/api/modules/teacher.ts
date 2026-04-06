import { request } from '../client'
import type { Exam, ExamRecord, QuestionBank, QuestionBankRequest, QuestionForm, StudentGrade, GradeStatistics, GradeFilterRequest, AnalyticsData, AnalyticsFilterRequest, CheatingRecord, ClassExam, PageResponse, ExamDetail, Question, StudentPaper, StudentPaperDetail, GradingScoreRequest, GradingResponse } from '@/types'

// 教师端 API
export const teacherApi = {
  // 获取教师控制台统计数据
  getDashboardStats() {
    return request.get<{
      total_exams: number
      total_students: number
      graded_papers: number
      pending_papers: number
    }>('/teacher/dashboard/stats')
  },

  // 获取教师创建的考试列表
  getExams(params?: { page?: number; page_size?: number; status?: string }) {
    return request.get<PageResponse<Exam>>('/teacher/exams', { params })
  },

  // 创建考试
  createExam(data: Partial<Exam>) {
    return request.post<Exam>('/teacher/exams/create', data)
  },

  // 更新考试
  updateExam(examId: number, data: Partial<Exam>) {
    return request.put<Exam>(`/teacher/exams/${examId}`, data)
  },

  // 发布考试
  publishExam(examId: number){
    return request.put<Exam>(`/teacher/exams/${examId}/publish`)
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

  // ========== 阅卷相关 API ==========
  // 获取待阅卷的学生答卷列表
  getGradingList(examId: number, status?: string) {
    return request.get<{ exam_id: string; exam_name: string; class_name: string; papers: StudentPaper[] }>(
      `/teacher/exams/${examId}/grading`,
      { params: status ? { status } : undefined }
    )
  },

  // 获取学生答卷详情（含题目和答案）
  getStudentPaper(examId: number, studentId: number) {
    return request.get<StudentPaperDetail>(`/teacher/exams/${examId}/grading/${studentId}`)
  },

  // 提交阅卷评分
  submitGrading(examId: number, data: GradingScoreRequest) {
    return request.put<GradingResponse>(`/teacher/exams/${examId}/grading`, data)
  },

  // 获取考试统计分析
  getStatistics(examId: number) {
    return request.get(`/teacher/statistics?exam_id=${examId}`)
  },

  // 获取考试详情（包含题目列表）
  getExamDetail(examId: number) {
    return request.get<ExamDetail>(`/teacher/exams/detail/${examId}`)
  },

  // 添加题目到考试
  addQuestionsToExam(examId: number, questionIds: number[], questionPoints: Record<number, number> = {}) {
    return request.post(`/teacher/exams/${examId}/questions`, {
      question_ids: questionIds,
      question_points: questionPoints
    })
  },

  // 从考试中删除题目
  removeQuestionFromExam(examId: number, questionId: number) {
    return request.delete(`/teacher/exams/${examId}/questions/${questionId}`)
  },

  // 批量更新考试题目分值
  updateQuestionPoints(examId: number, questionPoints: Record<number, number>) {
    return request.put(`/teacher/exams/${examId}/questions/points`, {
      question_points: questionPoints
    })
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
    for (const bankId of bankIds){
      this.deleteQuestionBank(bankId)
    }
  },

  // 导入题库
  importQuestionBank(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return request.post<QuestionBank>('/teacher/question-banks/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },

  // ========== 题目相关 API ==========
  // 创建题目
  createQuestion(data: QuestionForm) {
    return request.post('/teacher/questions/create', data)
  },

  // 更新题目
  updateQuestion(questionId: number, data: QuestionForm) {
    return request.put(`/teacher/questions/${questionId}`, data)
  },

  // 删除题目
  deleteQuestion(questionId: number) {
    return request.delete(`/teacher/questions/${questionId}`)
  },

  // 获取题库中的题目列表
  getQuestions(bankId: number) {
    return request.get<QuestionForm[]>(`/teacher/question-banks/${bankId}/questions`)
  },

  // ========== 学生成绩相关 API ==========
  // 获取学生成绩列表
  getStudentGrades(params?: GradeFilterRequest & { page?: number; page_size?: number }) {
    return request.get<PageResponse<StudentGrade>>('/teacher/student-grades', { params })
  },

  // 获取班级考试列表（按班级名称查询该班级的所有考试）
  getClassExams(class_name: string) {
    return request.get<ClassExam[]>('/teacher/student-grades/class-exams', { params: { class_name } })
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
  // 获取已完成考试列表（用于统计页面选择）
  getAnalyticsExams(params?: { class_name?: string; semester?: string }) {
    return request.get<
      { id: number; exam_id: string; exam_name: string; class_name: string; semester: string; subject: string; start_time: string | null; end_time: string | null }[]
    >('/teacher/analytics/exams', { params })
  },

  // 获取数据统计
  getAnalytics(params?: { exam_id?: number; class_name?: string; semester?: string }) {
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
