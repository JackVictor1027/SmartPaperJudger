import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api'
import type { UserInfo, LoginRequest } from '@/types'

export const useUserStore = defineStore('user', () => {
  // 状态
  const token = ref<string>(localStorage.getItem('access_token') || '')
  const userInfo = ref<UserInfo | null>(
    localStorage.getItem('user') ? JSON.parse(localStorage.getItem('user')!) : null
  )

  // 计算属性
  const isLoggedIn = computed(() => !!token.value)
  const userRole = computed(() => userInfo.value?.role)
  const isTeacher = computed(() => userRole.value === 'teacher')
  const isStudent = computed(() => userRole.value === 'student')

  // 方法
  async function login(credentials: LoginRequest) {
    const response = await authApi.login(credentials)
    token.value = response.access_token
    userInfo.value = response.user

    // 持久化存储
    localStorage.setItem('access_token', response.access_token)
    localStorage.setItem('user', JSON.stringify(response.user))

    return response
  }

  async function logout(role: string) {
    try {
      await authApi.logout(role)
    } finally {
      // 清除本地状态
      token.value = ''
      userInfo.value = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('user')
    }
  }

  function setUserInfo(user: UserInfo) {
    userInfo.value = user
    localStorage.setItem('user', JSON.stringify(user))
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    userRole,
    isTeacher,
    isStudent,
    login,
    logout,
    setUserInfo
  }
})
