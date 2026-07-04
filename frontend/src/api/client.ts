import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import type { ApiError } from '@/types/api'

const client = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

client.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token')
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

client.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiError>) => {
    const status = error.response?.status
    const errData = error.response?.data?.error

    if (status === 401) {
      const refreshToken = localStorage.getItem('refresh_token')
      if (refreshToken && error.config && !(error.config as any)._retry) {
        (error.config as any)._retry = true
        try {
          const res = await axios.post('/api/v1/auth/refresh', { refresh_token: refreshToken })
          const { access_token, refresh_token: newRefresh } = res.data.data
          localStorage.setItem('access_token', access_token)
          localStorage.setItem('refresh_token', newRefresh)
          if (error.config.headers) {
            error.config.headers.Authorization = `Bearer ${access_token}`
          }
          return client(error.config)
        } catch {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/login'
        }
      } else {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.location.href = '/login'
      }
    }

    if (status === 409) {
      ElMessage.warning(errData?.message || '数据已被他人修改，请刷新后重试')
      return Promise.reject(error)
    }

    const msg = errData?.message || '请求失败'
    ElMessage.error(msg)
    return Promise.reject(error)
  }
)

export default client
