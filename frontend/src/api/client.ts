import axios, { type AxiosInstance, type AxiosRequestConfig, type AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'

// 创建 axios 实例
const apiClient: AxiosInstance = axios.create({
  baseURL: '/api', // 使用 Vite 代理（代理会去掉 /api 前缀）
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器 - 添加 token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器 - 统一处理错误
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    // 对于 blob 类型的响应，直接返回完整的 response 对象
    // 这样前端可以访问 response.headers 等信息
    if (response.config.responseType === 'blob') {
      return response
    }
    return response.data
  },
  async (error) => {
    let message = error.message || '请求失败'

    // 处理 blob 类型的错误响应（如下载文件失败）
    if (error.response?.data instanceof Blob) {
      try {
        const text = await error.response.data.text()
        try {
          const json = JSON.parse(text)
          message = json.detail || json.message || message
        } catch {
          message = text || message
        }
      } catch {
        // 解析失败，使用默认消息
      }
    } else if (error.response?.data?.message) {
      message = error.response.data.message
    } else if (error.response?.data?.detail) {
      message = error.response.data.detail
    }

    ElMessage.error(message)

    // 处理 401 未授权
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }

    return Promise.reject(error)
  }
)

// 封装请求方法
export const request = {
  get<T = any>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return apiClient.get(url, config)
  },

  post<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return apiClient.post(url, data, config)
  },

  put<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return apiClient.put(url, data, config)
  },

  delete<T = any>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return apiClient.delete(url, config)
  },

  patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return apiClient.patch(url, data, config)
  }
}

export default apiClient
