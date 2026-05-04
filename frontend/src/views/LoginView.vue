<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { User, Lock } from '@element-plus/icons-vue'
import type { LoginRequest, UserRole } from '@/types'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const loginForm = reactive<LoginRequest>({
  username: '',
  password: '',
  role: 'teacher' as UserRole
})

const loading = ref(false)
const activeRole = ref<UserRole>('teacher')

const handleRoleChange = (role: UserRole) => {
  activeRole.value = role
  loginForm.role = role
}

const handleLogin = async () => {
  if (!loginForm.username || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }

  loading.value = true
  try {
    await userStore.login(loginForm)
    ElMessage.success('登录成功')

    const redirect = (route.query.redirect as string) || undefined
    if (loginForm.role === 'teacher') {
      router.push({ name: 'TeacherQuestionBanks' })
    } else {
      router.push(redirect || { name: 'StudentDashboard' })
    }
  } catch (error) {
    console.error('登录失败:', error)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <h1>SmartPaperJudger</h1>
        <p>智能试卷批改系统</p>
      </div>

      <div class="role-tabs">
        <div
          class="role-tab"
          :class="{ active: activeRole === 'teacher' }"
          @click="handleRoleChange('teacher')"
        >
          <el-icon><User /></el-icon>
          <span>教师登录</span>
        </div>
        <div
          class="role-tab"
          :class="{ active: activeRole === 'student' }"
          @click="handleRoleChange('student')"
        >
          <el-icon><Reading /></el-icon>
          <span>学生登录</span>
        </div>
      </div>

      <el-form :model="loginForm" class="login-form">
        <el-form-item>
          <el-input
            v-model="loginForm.username"
            placeholder="请输入您的姓名"
            :prefix-icon="User"
            size="large"
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item>
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-button"
            @click="handleLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <div class="login-footer">
        <p>测试账号: teacher / 123456</p>
        <p>学生账号: student / 123456</p>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { Reading } from '@element-plus/icons-vue'

export default {
  components: { Reading }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #0f80f6 100%);
}

.login-card {
  width: 400px;
  padding: 40px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.login-header h1 {
  font-size: 28px;
  color: #333;
  margin-bottom: 8px;
}

.login-header p {
  font-size: 14px;
  color: #999;
}

.role-tabs {
  display: flex;
  margin-bottom: 30px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  overflow: hidden;
}

.role-tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px;
  cursor: pointer;
  transition: all 0.3s;
  background: #f5f5f5;
}

.role-tab.active {
  background: #409eff;
  color: white;
}

.role-tab:hover:not(.active) {
  background: #e8e8e8;
}

.login-form {
  margin-bottom: 20px;
}

.login-button {
  width: 100%;
}

.login-footer {
  text-align: center;
  font-size: 12px;
  color: #999;
}

.login-footer p {
  margin: 4px 0;
}
</style>
