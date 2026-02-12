import { request } from '../client'
import type { LoginRequest, LoginResponse, UserRole } from '@/types'

// 认证相关 API
export const authApi = {
  // 用户登录 - 根据角色选择不同的端点
  login(data: LoginRequest) {
    const path = data.role === 'teacher' ? '/teacher/login' : '/student/login'
    return request.post<LoginResponse>(path, data)
  },

  // 用户登出
  logout(role:string) {
    const path = role === 'teacher' ? '/teacher/logout' : '/student/logout'
    return request.post(path)
  }
}
