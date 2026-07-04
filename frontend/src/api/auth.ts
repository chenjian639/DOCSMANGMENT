import client from './client'
import type { ApiResponse } from '@/types/api'
import type { LoginRequest, RegisterRequest, TokenResponse, UserInfo } from '@/types/auth'

export function loginApi(data: LoginRequest) {
  return client.post<ApiResponse<TokenResponse>>('/auth/login', data)
}

export function registerApi(data: RegisterRequest) {
  return client.post<ApiResponse<TokenResponse>>('/auth/register', data)
}

export function refreshTokenApi(refresh_token: string) {
  return client.post<ApiResponse<TokenResponse>>('/auth/refresh', { refresh_token })
}

export function getMeApi() {
  return client.get<ApiResponse<UserInfo>>('/auth/me')
}
