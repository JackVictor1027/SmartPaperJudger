import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/teacher',
    name: 'TeacherLayout',
    component: () => import('@/views/teacher/LayoutView.vue'),
    meta: { requiresAuth: true, role: 'teacher' },
    redirect: '/teacher/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'TeacherDashboard',
        component: () => import('@/views/teacher/DashboardView.vue'),
        meta: { title: '教师控制台' }
      },
      {
        path: 'question-banks',
        name: 'TeacherQuestionBanks',
        component: () => import('@/views/teacher/QuestionBankView.vue'),
        meta: { title: '试题管理' }
      },
      {
        path: 'student-grades',
        name: 'TeacherStudentGrades',
        component: () => import('@/views/teacher/StudentGradesView.vue'),
        meta: { title: '学生成绩管理' }
      },
      {
        path: 'analytics',
        name: 'TeacherAnalytics',
        component: () => import('@/views/teacher/AnalyticsView.vue'),
        meta: { title: '数据统计与分析' }
      },
      {
        path: 'cheating',
        name: 'TeacherCheating',
        component: () => import('@/views/teacher/CheatingView.vue'),
        meta: { title: '作弊监测' }
      },
      {
        path: 'exams',
        name: 'TeacherExams',
        component: () => import('@/views/teacher/ExamsView.vue'),
        meta: { title: '考试管理' }
      },
      {
        path: 'exams/create',
        name: 'CreateExam',
        component: () => import('@/views/teacher/ExamCreateView.vue'),
        meta: { title: '创建考试' }
      },
      {
        path: 'exams/:id',
        name: 'ExamDetail',
        component: () => import('@/views/teacher/ExamDetailView.vue'),
        meta: { title: '考试详情' }
      },
      {
        path: 'exams/:id/grading',
        name: 'ExamGrading',
        component: () => import('@/views/teacher/ExamGradingView.vue'),
        meta: { title: '阅卷' }
      }
    ]
  },
  {
    path: '/student',
    name: 'StudentLayout',
    component: () => import('@/views/student/LayoutView.vue'),
    meta: { requiresAuth: true, role: 'student' },
    redirect: '/student/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'StudentDashboard',
        component: () => import('@/views/student/DashboardView.vue'),
        meta: { title: '学生控制台' }
      },
      {
        path: 'exams',
        name: 'StudentExams',
        component: () => import('@/views/student/ExamsView.vue'),
        meta: { title: '现有考试' }
      },
      {
        path: 'exams/:id',
        name: 'TakeExam',
        component: () => import('@/views/student/TakeExamView.vue'),
        meta: { title: '参加考试' }
      },
      {
        path: 'results',
        name: 'StudentResults',
        component: () => import('@/views/student/ResultsView.vue'),
        meta: { title: '考试记录与成绩' }
      },
      {
        path: 'results/:id',
        name: 'ExamResultDetail',
        component: () => import('@/views/student/ExamResultDetailView.vue'),
        meta: { title: '试卷详情' }
      },
      {
        path: 'feedback',
        name: 'StudentFeedback',
        component: () => import('@/views/student/FeedbackView.vue'),
        meta: { title: '个性化学习反馈' }
      },
      {
        path: 'cheating',
        name: 'StudentCheating',
        component: () => import('@/views/student/CheatingView.vue'),
        meta: { title: '作弊记录与处罚' }
      },
      {
        path: 'tutor',
        name: 'StudentTutor',
        component: () => import('@/views/student/TutorView.vue'),
        meta: { title: 'AI助教' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: '页面不存在' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()

  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - SmartPaperJudger`
  }

  // 检查是否需要登录
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'Login', query: { redirect: to.fullPath } })
    return
  }

  // 检查角色权限
  if (to.meta.role && userStore.userRole !== to.meta.role) {
    if (userStore.isTeacher) {
      next({ name: 'TeacherDashboard' })
    } else if (userStore.isStudent) {
      next({ name: 'StudentDashboard' })
    } else {
      next({ name: 'Login' })
    }
    return
  }

  // 已登录用户访问登录页，跳转到对应控制台
  if (to.name === 'Login' && userStore.isLoggedIn) {
    if (userStore.isTeacher) {
      next({ name: 'TeacherDashboard' })
    } else {
      next({ name: 'StudentDashboard' })
    }
    return
  }

  next()
})

export default router
