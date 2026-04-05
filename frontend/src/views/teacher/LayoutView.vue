<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import {
  HomeFilled,
  Document,
  DataAnalysis,
  User,
  SwitchButton,
  FolderOpened,
  Notebook,
  TrendCharts,
  Warning
} from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

const handleLogout = async () => {
  await userStore.logout('teacher')
  router.push({ name: 'Login' })
}

const menuItems = [
  { path: '/teacher/dashboard', icon: HomeFilled, title: '控制台' },
  { path: '/teacher/question-banks', icon: FolderOpened, title: '试题管理' },
  { path: '/teacher/student-grades', icon: TrendCharts, title: '成绩报告与统计' },
  { path: '/teacher/exams', icon: Document, title: '考试组织' },
  // { path: '/teacher/analytics', icon: TrendCharts, title: '数据统计与分析' },
  { path: '/teacher/cheating', icon: Warning, title: '作弊监测' }
]
</script>

<template>
  <el-container class="layout-container">
    <el-aside width="240px" class="sidebar">
      <div class="sidebar-header">
        <h2>SmartPaperJudger</h2>
        <span class="subtitle">教师端</span>
      </div>

      <el-menu
        :default-active="$route.path"
        router
        class="sidebar-menu"
      >
        <el-menu-item
          v-for="item in menuItems"
          :key="item.path"
          :index="item.path"
        >
          <el-icon>
            <component :is="item.icon" />
          </el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-footer">
        <div class="user-info">
          <el-avatar :size="32">
            <el-icon><User /></el-icon>
          </el-avatar>
          <span class="username">{{ userStore.userInfo?.name || userStore.userInfo?.username }}</span>
        </div>
        <el-button
          type="danger"
          :icon="SwitchButton"
          text
          @click="handleLogout"
        >
          退出登录
        </el-button>
      </div>
    </el-aside>

    <el-main class="main-content">
      <RouterView />
    </el-main>
  </el-container>
</template>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background: #2c3e50;
  color: white;
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 24px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.sidebar-header h2 {
  font-size: 18px;
  margin: 0;
  font-weight: 600;
}

.subtitle {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
}

.sidebar-menu {
  flex: 1;
  border: none;
  background: transparent;
}

:deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.8);
}

:deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.1);
}

:deep(.el-menu-item.is-active) {
  background: #409eff;
  color: white;
}

.sidebar-footer {
  padding: 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.username {
  font-size: 14px;
}

:deep(.el-button--danger-text) {
  color: rgba(255, 255, 255, 0.6);
  justify-content: flex-start;
  padding-left: 0;
}

:deep(.el-button--danger-text:hover) {
  color: #f56c6c;
}

.main-content {
  background: #f5f7fa;
  padding: 24px;
  overflow-y: auto;
}
</style>
