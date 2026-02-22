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

// 考试选项类型
export interface ExamOption {
  id: number
  exam_id: string
  exam_name: string
  class_name: string
  semester: string
  subject: string
  start_time: string | null
  end_time: string | null
}

// 考试状态
export enum ExamStatus {
  DRAFT = 'draft',
  PUBLISHED = 'published',
  ONGOING = 'ongoing',
  FINISHED = 'finished'
}

// 考试
export interface Exam {
  id: number
  exam_id:string
  exam_name: string,
  description: string,
  semester: string,
  subject: string,
  class_name: string,
  start_time: string,
  end_time: string,
  limit_time: number,
  total_points: number,
  creator_id: number,
  status: ExamStatus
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

// 考试记录（带考试详情）
export interface ExamRecordWithDetails {
  id: number
  exam_id: number
  exam_title: string
  exam_subject?: string
  exam_start_time: string
  exam_duration: number
  exam_total_points: number
  student_id: number
  submitted_at: string
  score?: number
  status: ExamStatus
}

// 作弊记录
export interface CheatingRecord {
  id: number
  exam_record_id: number
  exam_id: number
  exam_title?: string
  student_id: number
  type: string
  description: string
  evidence?: string
  detected_at: string
  appealed: boolean
  appeal_status?: 'pending' | 'approved' | 'rejected'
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

// 学习反馈记录
export interface FeedbackRecord {
  id: number
  exam_id: number
  exam_title: string
  exam_subject?: string
  exam_time: string
  has_feedback: boolean
  feedback_url?: string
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

// 题库
export interface QuestionBank {
  id: number
  name: string
  description: string
  author_id: number
  author_name?: string  // 教师姓名（从 teacher 表 JOIN 获取）
  question_count?: number
  update_time: string
}

// 题库创建/更新请求
export interface QuestionBankRequest {
  author_id: number
  name: string
  description: string
  questions:QuestionForm[]
}

// 题库导入请求
export interface QuestionBankImportRequest {
  file: File
}

// 题目表单（用于创建/编辑题目，不需要id）
export interface QuestionForm {
  id?: number  // 编辑时存在，创建时为空
  bank_id:number
  type: QuestionType
  content: string
  options: string[]  // 单选/多选题的选项
  correct_answer: string  // 单选为选项索引(0-3)，多选为索引数组(0,1,2)
  analysis?: string
}

// 学生成绩
export interface StudentGrade {
  id: number
  student_id: string
  student_name: string
  class_name: string
  subject: string
  semester: string
  score: number
  rank: number
  exam_id: number
}

// 成绩统计
export interface GradeStatistics {
  average_score: number
  pass_rate: number
  excellence_rate: number
  total_count: number
}

// 成绩筛选请求
export interface GradeFilterRequest {
  class_name?: string
  exam_name?: string
  exam_ids?: string[]  // 添加 exam_ids 数组
  semester?: string
  sort_by?: 'score_desc' | 'score_asc' | 'student_id'
}

// 班级考试信息
export interface ClassExam {
  exam_id: string
  exam_name: string
  subject: string
  semester: string
}

// 数据统计
export interface AnalyticsData {
  overview: {
    total_exams: number
    total_students: number
    average_score: number
    pass_rate: number
  }
  score_distribution: {
    range: string
    count: number
  }[]
  score_trend: {
    date: string
    average_score: number
  }[]
  question_accuracy: {
    question_type: string
    accuracy: number
  }[]
  class_participation: {
    class_name: string
    participation_rate: number
  }[]
}

// 统计筛选请求
export interface AnalyticsFilterRequest {
  exam_id?: number
  class_name?: string
  semester?: string
}

// AI 助教消息
export interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}

// AI 助教会话
export interface Conversation {
  id: number
  student_id: number
  title?: string
  created_at: string
  updated_at: string
}

// 考试详情（包含题目列表）
export interface ExamDetail extends Exam {
  questions: Question[]
}

// 添加题目到考试请求
export interface AddQuestionToExamRequest {
  exam_id: number
  question_ids: number[]
}
