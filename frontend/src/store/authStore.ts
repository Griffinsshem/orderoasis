/**
 * authStore.ts — Global Authentication State (Zustand)
 * ------------------------------------------------------
 * Single source of truth for auth state across the entire app.
 * Zustand is chosen over Context because:
 *   - No provider wrapper needed
 *   - Components only re-render when their slice changes
 *   - Works outside React components (middleware, utils)
 */

import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import type { User } from '@/types/auth.types'
import { apiPost, apiGet, getErrorMessage } from '@/lib/api'

interface AuthStore {
  // ── STATE ── 
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean

  // ── ACTIONS ── 
  login: (email: string, password: string, totpCode?: string) => Promise<void>
  register: (data: RegisterData) => Promise<void>
  logout: () => Promise<void>
  fetchCurrentUser: () => Promise<void>
  setUser: (user: User | null) => void
  setLoading: (loading: boolean) => void 
}

interface RegisterData {
  full_name: string
  email: string
  password: string
  role?: string
}

const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      // ── INITIAL STATE ── 
      user: null,
      isLoading: false,
      isAuthenticated: false,

      // ── LOGIN ── 
      login: async (email, password, totpCode) => {
        set({ isLoading: true })
        try {
          const response = await apiPost<{ user: User; message: string }>(
            '/auth/login',
            { email, password, totp_code: totpCode || undefined }
          )
          set({
            user: response.user,
            isAuthenticated: true,
            isLoading: false,
          })
        } catch (error) {
          set({ isLoading: false })
          throw new Error(getErrorMessage(error))
        }
      },

      // ── REGISTER ──
      register: async (data) => {
        set({ isLoading: true })
        try {
          await apiPost('/auth/register', data)
          set({ isLoading: false })
        } catch (error) {
          set({ isLoading: false })
          throw new Error(getErrorMessage(error))
        }
      },

      // ── LOGOUT ── 
      logout: async () => {
        try {
          await apiPost('/auth/logout')
        } catch {
          // Even if API call fails, clear local state
        } finally {
          set({ user: null, isAuthenticated: false })
        }
      },

      // ── FETCH CURRENT USER ── 
      fetchCurrentUser: async () => {
        set({ isLoading: true })
        try {
          const response = await apiGet<{ user: User }>('/auth/me')
          set({
            user: response.user,
            isAuthenticated: true,
            isLoading: false,
          })
        } catch {
          set({ user: null, isAuthenticated: false, isLoading: false })
        }
      },

      // ── SETTERS ── 
      setUser: (user) => set({ user, isAuthenticated: !!user }),
      setLoading: (isLoading) => set({ isLoading }),
    }),
    {
      name: 'orderoasis-auth',   
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

export default useAuthStore
