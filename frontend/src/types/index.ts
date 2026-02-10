// 用户角色
export enum UserRole {
  TEACHER = 'teacher',
  STUDENT = 'student'
}

// 登录请求
export interface LoginRequest {
  username: string
  password: string
  role: UserRole
}

// 登录响应
export interface LoginResponse {
  access_token: string
  token_type: string
  user: UserInfo
}

// 用户信息
export interface UserInfo {
  id: number
  username: string
  name: string
  role: UserRole
  avatar?: string
}

// 题目类型
export enum QuestionType {
  SINGLE_CHOICE = 'single_choice',
  MULTIPLE_CHOICE = 'multiple_choice',
  FILL_BLANK = 'fill_blank',
  SHORT_ANSWER = 'short_answer',
  ESSAY = 'essay'
}

// 题目
export interface Question {
  id: number
  type: QuestionType
  content: string
  options?: string[]
  correct_answer: string
  points: number
  analysis?: string
}

// 考试状态
export enum ExamStatus {
  DRAFT = 'draft',
  PUBLISHED = 'published',
  IN_PROGRESS = 'in_progress',
  FINISHED = 'finished',
  GRADED = 'graded'
}

// 考试
export interface Exam {
  id: number
  title: string
  description: string
  class_id: number
  teacher_id: number
  start_time: string
  end_time: string
  duration: number
  total_points: number
  status: ExamStatus
  created_at: string
  updated_at: string
}

// 考卷
export interface ExamPaper {
  id: number
  exam_id: number
  questions: Question[]
}

// 答题记录
export interface Answer {
  question_id: number
  answer: string
  points?: number
}

// 考试记录
export interface ExamRecord {
  id: number
  exam_id: number
  student_id: number
  answers: Answer[]
  submitted_at: string
  score?: number
  status: ExamStatus
}

// 作弊记录
export interface CheatingRecord {
  id: number
  exam_record_id: number
  student_id: number
  type: string
  description: string
  evidence?: string
  detected_at: string
  appealed: boolean
}

// 申诉记录
export interface AppealRecord {
  id: number
  cheating_record_id: number
  student_id: number
  reason: string
  status: 'pending' | 'approved' | 'rejected'
  created_at: string
  processed_at?: string
}

// 学习反馈
export interface LearningFeedback {
  exam_record_id: number
  student_id: number
  weak_points: string[]
  suggestions: string[]
  recommended_resources: string[]
}

// API 响应基础类型
export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
}

// 分页请求
export interface PageRequest {
  page: number
  page_size: number
}

// 分页响应
export interface PageResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
