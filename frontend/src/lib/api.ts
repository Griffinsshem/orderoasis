/**
 * api.ts — Axios HTTP Client Configuration
 * -----------------------------------------
 * Central API client used by ALL frontend requests.
 * Handles: base URL, credentials, auth headers,
 * automatic token refresh on 401, error normalization.
 */

import axios, { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from 'axios'
import type { ApiError } from '@/types/auth.types'


const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000/api'

const api = axios.create({
  baseURL: BASE_URL,

  withCredentials: true,

  timeout: 15000,

  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
})

// ── REQUEST INTERCEPTOR ── 
// Runs before EVERY request is sent
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (typeof window !== 'undefined') {
      const csrfToken = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrf_access_token='))
        ?.split('=')[1]

      if (csrfToken && config.headers) {
        config.headers['X-CSRF-TOKEN'] = csrfToken
      }
    }
    return config
  },
  (error) => Promise.reject(error)
)

// ── RESPONSE INTERCEPTOR ── 
// Runs after EVERY response (success or error)
let isRefreshing = false
let failedQueue: Array<{
  resolve: (value: unknown) => void
  reject: (reason: unknown) => void
}> = []

const processQueue = (error: AxiosError | null) => {
  failedQueue.forEach(({ resolve, reject }) => {
    if (error) {
      reject(error)
    } else {
      resolve(undefined)
    }
  })
  failedQueue = []
}

api.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError<ApiError>) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

    if (error.response?.status === 401 && !originalRequest._retry) {

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        }).then(() => api(originalRequest))
          .catch(err => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        await api.post('/auth/refresh')
        processQueue(null)
        return api(originalRequest) 
      } catch (refreshError) {
        processQueue(refreshError as AxiosError)
        if (typeof window !== 'undefined') {
          window.location.href = '/login'
        }
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(error)
  }
)

// ── TYPED API HELPERS ─ 
// Convenience wrappers that return typed data directly

export const apiGet = async <T>(url: string): Promise<T> => {
  const response = await api.get<T>(url)
  return response.data
}

export const apiPost = async <T>(url: string, data?: unknown): Promise<T> => {
  const response = await api.post<T>(url, data)
  return response.data
}

export const apiPatch = async <T>(url: string, data?: unknown): Promise<T> => {
  const response = await api.patch<T>(url, data)
  return response.data
}

export const apiDelete = async <T>(url: string): Promise<T> => {
  const response = await api.delete<T>(url)
  return response.data
}

// Helper to extract error message from AxiosError
export const getErrorMessage = (error: unknown): string => {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as ApiError | undefined
    return data?.message || data?.error || 'An unexpected error occurred.'
  }
  return 'An unexpected error occurred.'
}

export default api
